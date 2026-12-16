import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';

// This runs in Node.js - Don't use client-side code here (browser APIs, JSX...)

const config: Config = {
  title: '3D-Printed Bar-Top Arcade Build Guide',
  tagline: 'Full 1:1 Scale Interlocking Edition for 340 × 340 × 340 mm Printers',
  favicon: 'img/arcade-logo.svg',

  // Future flags, see https://docusaurus.io/docs/api/docusaurus-config#future
  future: {
    v4: true, // Improve compatibility with the upcoming Docusaurus v4
  },

  url: 'https://zabberwocki.github.io',
  baseUrl: '/retro-bartop-arcade/',
  organizationName: 'zabberwocki',
  projectName: 'retro-bartop-arcade',
  deploymentBranch: 'gh-pages',
  trailingSlash: false,

  onBrokenLinks: 'throw',

  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
  },

  presets: [
    [
      'classic',
      {
        docs: {
          sidebarPath: './sidebars.ts',
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],

  themeConfig: {
    image: 'img/03_assembled_3d_views.png',
    colorMode: {
      respectPrefersColorScheme: true,
    },
    navbar: {
      title: 'Bar-Top Arcade Build Guide',
      logo: {
        alt: 'Bar-Top Arcade Cabinet Logo',
        src: 'img/arcade-logo.svg',
      },
      items: [
        {
          type: 'docSidebar',
          sidebarId: 'guideSidebar',
          position: 'left',
          label: 'Build Guide',
        },
        {
          to: '/docs/tools-and-equipment',
          label: 'Tools & Equipment',
          position: 'left',
        },
        {
          to: '/docs/printing-and-slicer-guide',
          label: 'Print Settings',
          position: 'left',
        },
        {
          to: '/docs/assembly/sub-assemblies',
          label: 'Assembly',
          position: 'left',
        },
        {
          href: 'https://github.com/zabberwocki/retro-bartop-arcade',
          label: 'GitHub',
          position: 'right',
        },
      ],
    },
    footer: {
      style: 'dark',
      links: [
        {
          title: 'Getting Started',
          items: [
            {
              label: 'Overview & Specs',
              to: '/docs/intro',
            },
            {
              label: 'Tools & Extra Equipment',
              to: '/docs/tools-and-equipment',
            },
            {
              label: '3D Printing & Slicer Guide',
              to: '/docs/printing-and-slicer-guide',
            },
          ],
        },
        {
          title: 'Assembly Walkthrough',
          items: [
            {
              label: 'Phase 1: Flat Sub-Assemblies',
              to: '/docs/assembly/sub-assemblies',
            },
            {
              label: 'Phase 2: Cabinet Shell',
              to: '/docs/assembly/cabinet-shell',
            },
            {
              label: 'Phase 3: Electronics & Wiring',
              to: '/docs/assembly/electronics-and-finishing',
            },
          ],
        },
        {
          title: 'Reference',
          items: [
            {
              label: 'Customization & Scripts',
              to: '/docs/customization',
            },
            {
              label: 'Raspberry Pi 5 OS Image',
              href: 'https://github.com/zabberwocki/retro-bartop-arcade/releases/latest',
            },
            {
              label: 'GitHub Repository',
              href: 'https://github.com/zabberwocki/retro-bartop-arcade',
            },
          ],
        },
      ],
      copyright: `ILTMS Bar-Top Arcade 3D-Print Build Guide. Built with Docusaurus.`,
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.dracula,
      additionalLanguages: ['powershell', 'python'],
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
