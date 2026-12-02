// @ts-check
// Top navigation bar (themeConfig.navbar).

const navbar = {
  style: "dark",
  title: "",
  // For the scrollbar to be sticky or hide while scrolled down
  // hideOnScroll: true,
  logo: {
    alt: "Naas",
    href: "/",
    src: "/img/naas.png",
  },
  items: [
    // Left side: Clean navigation
    {
      to: "/",
      position: "left",
      label: "Ontology Essentials",
    },
    {
      to: "abi",
      position: "left",
      label: "ABI",
    },
    {
      to: "applications",
      position: "left",
      label: "Applications",
    },
    {
      to: "bfo",
      position: "left",
      label: "BFO",
    },
    {
      to: "cco",
      position: "left",
      label: "CCO",
    },
    // Right side: External actions & resources
    {
      to: "https://naas.ai/",
      label: "Try Platform",
      position: "right",
      className: "navbar__item--cta",
    },
    {
      to: "https://docs.naas.ai/",
      label: "Platform Docs",
      position: "right",
    },
    {
      type: "dropdown",
      label: "Resources",
      position: "right",
      items: [
        {
          to: "https://api.naas.ai/redoc",
          label: "API Reference",
        },
        {
          to: "https://github.com/jupyter-naas",
          label: "GitHub",
        },
        {
          to: "https://join.slack.com/t/naas-club/shared_invite/zt-1970s5rie-dXXkigAdEJYc~LPdQIEaLA",
          label: "Community (Slack)",
        },
      ],
    },
  ],
};

module.exports = {navbar};
