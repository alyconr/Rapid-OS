import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';
import {themes as prismThemes} from 'prism-react-renderer';

const config: Config = {
  title: 'Rapid OS',
  tagline: 'Your agent says "done". Rapid OS checks it.',
  url: 'https://alyconr.github.io',
  baseUrl: '/Rapid-OS/',
  organizationName: 'alyconr',
  projectName: 'Rapid-OS',
  onBrokenLinks: 'throw',
  trailingSlash: false,
  favicon: 'img/rapid-os-social-card.svg',

  i18n: {
    defaultLocale: 'en',
    locales: ['en', 'es'],
    localeConfigs: {
      en: {label: 'English', htmlLang: 'en-US'},
      es: {label: 'Español', htmlLang: 'es-ES'},
    },
  },

  presets: [
    [
      'classic',
      {
        docs: {
          path: '../docs',
          routeBasePath: '/',
          sidebarPath: './sidebars.ts',
          editUrl: 'https://github.com/alyconr/Rapid-OS/edit/main/docs/',
          showLastUpdateAuthor: true,
          showLastUpdateTime: true,
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],

  themeConfig: {
    image: 'img/rapid-os-social-card.svg',
    metadata: [
      {name: 'description', content: 'Rapid OS checks the work of AI coding agents: it runs the tests itself, records chained evidence, and asks a person before any change counts as finished. Works with Claude Code, Codex, Cursor, VS Code, Antigravity, OpenCode and Pi.'},
      {name: 'keywords', content: 'rapid-os, ai-coding-agents, claude-code, codex, cursor, test-strength, human-approval, evidence, spec-driven-development, ai-governance'},
      {property: 'og:title', content: 'Rapid OS — Your agent says "done". Rapid OS checks it.'},
      {property: 'og:description', content: 'Tests Rapid OS runs itself, tests that must fail without the change, chained evidence and approvals only a person can give, for every AI coding agent.'},
      {property: 'og:type', content: 'website'},
      {name: 'twitter:card', content: 'summary_large_image'},
      {name: 'twitter:title', content: 'Rapid OS — Your agent says "done". Rapid OS checks it.'},
      {name: 'twitter:description', content: 'Tests Rapid OS runs itself, tests that must fail without the change, chained evidence and approvals only a person can give, for every AI coding agent.'},
    ],
    navbar: {
      title: '⚡ RAPID OS',
      items: [
        {to: '/concepts/why-rapid-os', label: 'Why Rapid OS', position: 'left'},
        {to: '/getting-started', label: 'Getting Started', position: 'left'},
        {to: '/guides/shortcuts', label: 'Shortcuts', position: 'left'},
        {to: '/guides/modes', label: 'Modes', position: 'left'},
        {to: '/tutorials', label: 'Labs', position: 'left'},
        {to: '/cli', label: 'Reference', position: 'left'},
        {type: 'localeDropdown', position: 'right'},
        {
          href: 'https://github.com/alyconr/Rapid-OS',
          label: 'GitHub',
          position: 'right',
        },
      ],
    },
    footer: {
      style: 'dark',
      links: [
        {
          title: 'Learn',
          items: [
            {label: 'Why Rapid OS', to: '/concepts/why-rapid-os'},
            {label: 'What 3.16 Does', to: '/concepts/capabilities'},
            {label: 'Installation', to: '/installation'},
            {label: 'Getting Started', to: '/getting-started'},
            {label: 'Use Cases', to: '/guides/use-cases'},
          ],
        },
        {
          title: 'Practice',
          items: [
            {label: 'Hands-on Labs', to: '/tutorials'},
            {label: 'Shortcuts', to: '/guides/shortcuts'},
            {label: 'Engineering Modes', to: '/guides/modes'},
            {label: 'Signed Approvals', to: '/guides/signed-approvals'},
            {label: 'CI/CD Integration', to: '/guides/ci-cd-integration'},
          ],
        },
        {
          title: 'Reference',
          items: [
            {label: 'CLI', to: '/cli'},
            {label: 'RAPIDxxx Diagnostics', to: '/troubleshooting/diagnostics'},
            {label: 'Product Boundaries', to: '/concepts/product-boundaries'},
            {label: 'Orchestration Architecture', to: '/architecture/orchestration'},
            {label: 'Release v3.16.0', to: '/release-v3.16.0'},
          ],
        },
        {
          title: 'Project',
          items: [
            {label: 'Repository', href: 'https://github.com/alyconr/Rapid-OS'},
            {label: 'Discussions', href: 'https://github.com/alyconr/Rapid-OS/discussions'},
            {label: 'Issues', href: 'https://github.com/alyconr/Rapid-OS/issues'},
          ],
        },
      ],
      copyright: `Copyright © ${new Date().getFullYear()} Rapid OS. MIT License.`,
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.dracula,
      additionalLanguages: ['bash', 'powershell', 'json', 'toml', 'yaml'],
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
