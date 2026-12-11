# Deployment on AWS

Starting point for docs/DEPLOYMENT.md. Rapid OS does not deploy; you do.

## Target
- Containers on **Amazon ECS with AWS Fargate** (compute without servers to manage). Store the image in Amazon ECR.
- **AWS App Runner is no longer open to new customers**; AWS recommends ECS Express Mode for customers who are not already using it. Do not choose App Runner for a new project.
- Use infrastructure as code (Terraform or CloudFormation) and CI/CD from GitHub Actions or GitLab CI/CD without long-lived keys (OIDC): build, push to ECR, then update the service.

## Configuration and secrets
- Keep one configuration per environment (dev, staging, production) in the task definition variables.
- Store secrets in **AWS Secrets Manager** (database credentials, API keys, tokens); the task reads them at startup. Never put them in the repository or a versioned .env file.

## Managed services
| Role | AWS service |
|---|---|
| database (postgresql, mysql, mariadb) | Amazon RDS |
| database (mongodb) | Amazon DocumentDB (MongoDB-compatible; it is not MongoDB) |
| cache (redis, valkey) | Amazon ElastiCache (Valkey and Redis OSS engines) |
| queue (rabbitmq) | Amazon MQ (RabbitMQ) |
| stream (kafka) | Amazon MSK (Apache Kafka) |

## Verification and rollback
- Check the container and load balancer healthchecks before routing traffic; review logs and metrics after deployment.
- Rollback: return to the previous task-definition revision (the earlier image in ECR). Database migrations must remain backward-compatible.

## Official sources
- https://docs.aws.amazon.com/AmazonECS/latest/developerguide/Welcome.html
- https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html
- https://docs.aws.amazon.com/apprunner/latest/dg/what-is-apprunner.html
- https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Welcome.html
- https://docs.aws.amazon.com/documentdb/latest/developerguide/what-is.html
- https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/WhatIs.html
- https://docs.aws.amazon.com/amazon-mq/latest/developer-guide/welcome.html
- https://docs.aws.amazon.com/msk/latest/developerguide/what-is-msk.html
- https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html