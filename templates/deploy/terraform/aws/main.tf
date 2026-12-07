locals {
  name = "${var.app_name}-${var.environment}"
}

# Red: la VPC por defecto para empezar. En un despliegue corporate, sustitúyela por una VPC propia con
# subredes privadas para las tareas y la base de datos.
data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

resource "aws_ecr_repository" "app" {
  name                 = local.name
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/${local.name}"
  retention_in_days = 30
}

resource "aws_secretsmanager_secret" "app" {
  for_each = toset(var.secret_names)
  name     = "${local.name}/${each.value}"
}

resource "aws_security_group" "alb" {
  name   = "${local.name}-alb"
  vpc_id = data.aws_vpc.default.id

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_security_group" "task" {
  name   = "${local.name}-task"
  vpc_id = data.aws_vpc.default.id

  ingress {
    from_port       = var.port
    to_port         = var.port
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_lb" "app" {
  name               = substr(local.name, 0, 32)
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = data.aws_subnets.default.ids
}

resource "aws_lb_target_group" "app" {
  name        = substr(local.name, 0, 32)
  port        = var.port
  protocol    = "HTTP"
  target_type = "ip"
  vpc_id      = data.aws_vpc.default.id

  health_check {
    path    = var.health_path
    matcher = "200"
  }
}

# HTTP para empezar: añade un listener HTTPS con un certificado de ACM antes de producción.
resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.app.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app.arn
  }
}

data "aws_iam_policy_document" "ecs_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "execution" {
  name               = "${local.name}-execution"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume.json
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

data "aws_iam_policy_document" "read_secrets" {
  count = length(var.secret_names) == 0 ? 0 : 1
  statement {
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [for secret in aws_secretsmanager_secret.app : secret.arn]
  }
}

resource "aws_iam_role_policy" "read_secrets" {
  count  = length(var.secret_names) == 0 ? 0 : 1
  role   = aws_iam_role.execution.id
  policy = data.aws_iam_policy_document.read_secrets[0].json
}

resource "aws_ecs_cluster" "app" {
  name = local.name
}

resource "aws_ecs_task_definition" "app" {
  family                   = local.name
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.cpu
  memory                   = var.memory
  execution_role_arn       = aws_iam_role.execution.arn

  container_definitions = jsonencode([
    {
      name         = var.app_name
      image        = var.image
      essential    = true
      portMappings = [{ containerPort = var.port, protocol = "tcp" }]
      secrets = [
        for key, secret in aws_secretsmanager_secret.app : {
          name      = upper(replace(key, "-", "_"))
          valueFrom = secret.arn
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = aws_cloudwatch_log_group.app.name
          awslogs-region        = var.region
          awslogs-stream-prefix = "app"
        }
      }
    }
  ])
}

resource "aws_ecs_service" "app" {
  name            = local.name
  cluster         = aws_ecs_cluster.app.id
  task_definition = aws_ecs_task_definition.app.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = data.aws_subnets.default.ids
    security_groups  = [aws_security_group.task.id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.app.arn
    container_name   = var.app_name
    container_port   = var.port
  }

  # Si un despliegue no arranca, ECS vuelve a la versión anterior.
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  depends_on = [aws_lb_listener.http]
}

# Base de datos (RDS), solo si database_engine no está vacío. La contraseña la gestiona RDS en Secrets Manager.
resource "aws_security_group" "db" {
  count  = var.database_engine == "" ? 0 : 1
  name   = "${local.name}-db"
  vpc_id = data.aws_vpc.default.id

  ingress {
    from_port       = var.database_engine == "postgres" ? 5432 : 3306
    to_port         = var.database_engine == "postgres" ? 5432 : 3306
    protocol        = "tcp"
    security_groups = [aws_security_group.task.id]
  }
}

resource "aws_db_instance" "db" {
  count                       = var.database_engine == "" ? 0 : 1
  identifier                  = "${local.name}-db"
  engine                      = var.database_engine
  instance_class              = var.database_instance_class
  allocated_storage           = 20
  db_name                     = replace(var.app_name, "-", "_")
  username                    = "app"
  manage_master_user_password = true
  vpc_security_group_ids      = [aws_security_group.db[0].id]
  storage_encrypted           = true
  backup_retention_period     = 7
  deletion_protection         = var.environment == "production"
  skip_final_snapshot         = var.environment != "production"
  final_snapshot_identifier   = var.environment == "production" ? "${local.name}-final" : null
}

# Caché (ElastiCache con Valkey), solo si cache_node_type no está vacío.
resource "aws_security_group" "cache" {
  count  = var.cache_node_type == "" ? 0 : 1
  name   = "${local.name}-cache"
  vpc_id = data.aws_vpc.default.id

  ingress {
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [aws_security_group.task.id]
  }
}

resource "aws_elasticache_replication_group" "cache" {
  count                      = var.cache_node_type == "" ? 0 : 1
  replication_group_id       = substr("${local.name}-cache", 0, 40)
  description                = "Caché de ${local.name}"
  engine                     = "valkey"
  node_type                  = var.cache_node_type
  num_cache_clusters         = 1
  transit_encryption_enabled = true
  at_rest_encryption_enabled = true
  security_group_ids         = [aws_security_group.cache[0].id]
}

# Despliegue desde GitHub Actions sin claves (OIDC), solo para ese repositorio.
# El proveedor OIDC de GitHub existe una vez por cuenta: el segundo entorno de la misma cuenta lo reutiliza
# (create_github_oidc_provider = false).
resource "aws_iam_openid_connect_provider" "github" {
  count          = var.github_repository != "" && var.create_github_oidc_provider ? 1 : 0
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}

data "aws_iam_openid_connect_provider" "github" {
  count = var.github_repository != "" && !var.create_github_oidc_provider ? 1 : 0
  url   = "https://token.actions.githubusercontent.com"
}

# Despliegue desde GitLab CI/CD sin claves (OIDC), solo para ese proyecto y su rama protegida. GitLab no pone el
# entorno en el sub: staging y producción se separan con la rama protegida, las variables con alcance por entorno
# (AWS_ROLE_ARN) y el entorno protegido production.
resource "aws_iam_openid_connect_provider" "gitlab" {
  count          = var.gitlab_project_path != "" && var.create_gitlab_oidc_provider ? 1 : 0
  url            = local.gitlab_url
  client_id_list = ["sts.amazonaws.com"]
}

data "aws_iam_openid_connect_provider" "gitlab" {
  count = var.gitlab_project_path != "" && !var.create_gitlab_oidc_provider ? 1 : 0
  url   = local.gitlab_url
}

# Despliegue desde Jenkins sin claves (plugin OpenID Connect Provider), solo para el job de jenkins_subject. AWS lee
# las claves públicas del emisor: Jenkins debe ser accesible por HTTPS o publicarlas en un emisor alternativo.
resource "aws_iam_openid_connect_provider" "jenkins" {
  count          = var.jenkins_subject != "" && var.create_jenkins_oidc_provider ? 1 : 0
  url            = local.jenkins_issuer
  client_id_list = ["sts.amazonaws.com"]
}

data "aws_iam_openid_connect_provider" "jenkins" {
  count = var.jenkins_subject != "" && !var.create_jenkins_oidc_provider ? 1 : 0
  url   = local.jenkins_issuer
}

locals {
  ci_enabled     = var.github_repository != "" || var.gitlab_project_path != "" || var.jenkins_subject != ""
  gitlab_url     = trimsuffix(var.gitlab_url, "/")
  gitlab_host    = trimprefix(local.gitlab_url, "https://")
  jenkins_issuer = trimsuffix(var.jenkins_issuer_url, "/")
  jenkins_host   = trimprefix(local.jenkins_issuer, "https://")

  github_oidc_arn = var.github_repository == "" ? "" : (
    var.create_github_oidc_provider ? aws_iam_openid_connect_provider.github[0].arn : data.aws_iam_openid_connect_provider.github[0].arn
  )
  gitlab_oidc_arn = var.gitlab_project_path == "" ? "" : (
    var.create_gitlab_oidc_provider ? aws_iam_openid_connect_provider.gitlab[0].arn : data.aws_iam_openid_connect_provider.gitlab[0].arn
  )
  jenkins_oidc_arn = var.jenkins_subject == "" ? "" : (
    var.create_jenkins_oidc_provider ? aws_iam_openid_connect_provider.jenkins[0].arn : data.aws_iam_openid_connect_provider.jenkins[0].arn
  )
}

data "aws_iam_policy_document" "deployer_assume" {
  count = local.ci_enabled ? 1 : 0
  dynamic "statement" {
    for_each = var.github_repository == "" ? [] : [1]
    content {
      actions = ["sts:AssumeRoleWithWebIdentity"]
      principals {
        type        = "Federated"
        identifiers = [local.github_oidc_arn]
      }
      condition {
        test     = "StringEquals"
        variable = "token.actions.githubusercontent.com:aud"
        values   = ["sts.amazonaws.com"]
      }
      condition {
        test     = "StringLike"
        variable = "token.actions.githubusercontent.com:sub"
        values   = ["repo:${var.github_repository}:environment:${var.environment}"]
      }
    }
  }
  dynamic "statement" {
    for_each = var.gitlab_project_path == "" ? [] : [1]
    content {
      actions = ["sts:AssumeRoleWithWebIdentity"]
      principals {
        type        = "Federated"
        identifiers = [local.gitlab_oidc_arn]
      }
      condition {
        test     = "StringEquals"
        variable = "${local.gitlab_host}:aud"
        values   = ["sts.amazonaws.com"]
      }
      condition {
        test     = "StringEquals"
        variable = "${local.gitlab_host}:sub"
        values   = ["project_path:${var.gitlab_project_path}:ref_type:branch:ref:${var.gitlab_ref}"]
      }
    }
  }
  dynamic "statement" {
    for_each = var.jenkins_subject == "" ? [] : [1]
    content {
      actions = ["sts:AssumeRoleWithWebIdentity"]
      principals {
        type        = "Federated"
        identifiers = [local.jenkins_oidc_arn]
      }
      condition {
        test     = "StringEquals"
        variable = "${local.jenkins_host}:aud"
        values   = ["sts.amazonaws.com"]
      }
      condition {
        test     = "StringEquals"
        variable = "${local.jenkins_host}:sub"
        values   = [var.jenkins_subject]
      }
    }
  }
}

resource "aws_iam_role" "deployer" {
  count              = local.ci_enabled ? 1 : 0
  name               = "${local.name}-deployer"
  assume_role_policy = data.aws_iam_policy_document.deployer_assume[0].json
}

data "aws_iam_policy_document" "deployer" {
  count = local.ci_enabled ? 1 : 0
  statement {
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }
  statement {
    actions = [
      "ecr:BatchCheckLayerAvailability", "ecr:InitiateLayerUpload", "ecr:UploadLayerPart",
      "ecr:CompleteLayerUpload", "ecr:PutImage", "ecr:BatchGetImage",
    ]
    resources = [aws_ecr_repository.app.arn]
  }
  statement {
    actions   = ["ecs:DescribeServices", "ecs:UpdateService", "ecs:RegisterTaskDefinition", "ecs:DescribeTaskDefinition"]
    resources = ["*"]
  }
  statement {
    actions   = ["iam:PassRole"]
    resources = [aws_iam_role.execution.arn]
  }
}

resource "aws_iam_role_policy" "deployer" {
  count  = local.ci_enabled ? 1 : 0
  role   = aws_iam_role.deployer[0].id
  policy = data.aws_iam_policy_document.deployer[0].json
}
