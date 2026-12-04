import React from "react";
import clsx from "clsx";
import {
  ErrorCauseBoundary,
  ThemeClassNames,
  useColorMode,
  useThemeConfig,
} from "@docusaurus/theme-common";
import {
  splitNavbarItems,
  useNavbarMobileSidebar,
} from "@docusaurus/theme-common/internal";
import Link from "@docusaurus/Link";
import NavbarItem from "@theme/NavbarItem";
import SearchBar from "@theme/SearchBar";
import Wordmark from "@theme/Navbar/Wordmark";
import ProductSwitcher from "@theme/Navbar/ProductSwitcher";
import {GithubIcon, MenuIcon, MoonIcon, SunIcon} from "@theme/Navbar/Icons";
import styles from "./styles.module.css";

// Header after docs.naas.ai's DocsTopNav.tsx: menu button (mobile), the
// `naas / Ontology` wordmark, the product switcher, the section tabs
// (themeConfig.navbar.items), then search, theme toggle and GitHub.

const GITHUB_URL = "https://github.com/jupyter-naas/ontology";

function NavbarItems({items}) {
  return items.map((item, i) => (
    <ErrorCauseBoundary
      key={i}
      onError={(error) =>
        new Error(
          `A theme navbar item failed to render.
Please double-check the following navbar item (themeConfig.navbar.items) of your Docusaurus config:
${JSON.stringify(item, null, 2)}`,
          {cause: error},
        )
      }>
      <NavbarItem {...item} />
    </ErrorCauseBoundary>
  ));
}

function MenuButton() {
  const mobileSidebar = useNavbarMobileSidebar();
  if (mobileSidebar.disabled) {
    return null;
  }
  return (
    <button
      type="button"
      onClick={mobileSidebar.toggle}
      className={clsx(styles.square, styles.menuButton)}
      aria-label="Open navigation menu"
      aria-expanded={mobileSidebar.shown}>
      <MenuIcon className={styles.icon} />
    </button>
  );
}

// Both icons are rendered and CSS shows the one for the current theme, so the
// server-rendered HTML is right whatever the stored theme is.
function ThemeToggle() {
  const {disableSwitch} = useThemeConfig().colorMode;
  const {colorMode, setColorMode} = useColorMode();
  if (disableSwitch) {
    return null;
  }
  return (
    <button
      type="button"
      onClick={() => setColorMode(colorMode === "dark" ? "light" : "dark")}
      className={styles.square}
      aria-label="Toggle theme"
      title="Toggle theme">
      <SunIcon className={clsx(styles.icon, styles.sun)} />
      <MoonIcon className={clsx(styles.icon, styles.moon)} />
    </button>
  );
}

export default function NavbarContent() {
  const items = useThemeConfig().navbar.items;
  const [leftItems, rightItems] = splitNavbarItems(items);

  return (
    <div className={styles.inner}>
      <MenuButton />
      <Link to="/" className={styles.brand} aria-label="Naas Ontology home">
        <Wordmark className={styles.wordmark} />
        <span className={styles.brandSuffix}>
          <span className={styles.brandSlash} aria-hidden="true">
            /
          </span>
          <span className={styles.brandName}>Ontology</span>
        </span>
      </Link>
      <ProductSwitcher />
      <div
        className={clsx(
          ThemeClassNames.layout.navbar.containerLeft,
          styles.tabs,
        )}>
        <NavbarItems items={leftItems} />
      </div>
      <div
        className={clsx(
          ThemeClassNames.layout.navbar.containerRight,
          styles.actions,
        )}>
        <NavbarItems items={rightItems} />
        <div className={styles.search}>
          <SearchBar />
        </div>
        <ThemeToggle />
        <a
          href={GITHUB_URL}
          target="_blank"
          rel="noopener noreferrer"
          aria-label="GitHub"
          title="GitHub"
          className={styles.square}>
          <GithubIcon className={styles.icon} />
        </a>
      </div>
    </div>
  );
}
