module.exports = {
  title: 'Billit Reviewbot',
  url: 'http://localhost',
  baseUrl: '/',
  trailingSlash: false,
  onBrokenLinks: 'throw',
  i18n: { defaultLocale: 'ko', locales: ['ko'] },
  markdown: { format: 'detect', mermaid: true },
  presets: [
    [
      'classic',
      {
        docs: {
          path: '..',
          routeBasePath: '/',
          include: ['README.md', 'AGENTS.md', 'docs/**/*.md'],
          sidebarPath: './sidebars.js',
        },
        blog: false,
        pages: false,
      },
    ],
  ],
  clientModules: [require.resolve('./mermaid-fix.js')],
  themes: ['@docusaurus/theme-mermaid'],
  themeConfig: {
    navbar: { title: 'Billit Reviewbot' },
  },
};
