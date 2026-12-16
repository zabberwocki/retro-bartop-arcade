import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const sidebars: SidebarsConfig = {
  guideSidebar: [
    'intro',
    'tools-and-equipment',
    'printing-and-slicer-guide',
    {
      type: 'category',
      label: 'Assembly Walkthrough',
      collapsed: false,
      items: [
        'assembly/parts-inventory',
        'assembly/sub-assemblies',
        'assembly/cabinet-shell',
        'assembly/monitor-vesa-mount',
        'assembly/electronics-and-finishing',
      ],
    },
    'customization',
  ],
};

export default sidebars;
