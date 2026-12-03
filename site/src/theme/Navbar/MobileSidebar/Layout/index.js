import React from "react";
import clsx from "clsx";
import {ThemeClassNames} from "@docusaurus/theme-common";
import {useNavbarSecondaryMenu} from "@docusaurus/theme-common/internal";
import styles from "../styles.module.css";

// docs.naas.ai shows the section tabs and the page's sidebar in one drawer.
// Docusaurus slides between two panels ("Back to main menu"); here both are
// stacked: tabs on top, then the docs sidebar of the current section.
export default function NavbarMobileSidebarLayout({header, primaryMenu}) {
  const {content: secondaryContent} = useNavbarSecondaryMenu();
  return (
    <div
      className={clsx(
        ThemeClassNames.layout.navbar.mobileSidebar.container,
        "navbar-sidebar",
        styles.drawer,
      )}>
      {header}
      <div className={styles.body}>
        <div
          className={clsx(
            ThemeClassNames.layout.navbar.mobileSidebar.panel,
            styles.primary,
          )}>
          {primaryMenu}
        </div>
        {secondaryContent && (
          <div
            className={clsx(
              ThemeClassNames.layout.navbar.mobileSidebar.panel,
              "menu",
              styles.secondary,
            )}>
            {secondaryContent}
          </div>
        )}
      </div>
    </div>
  );
}
