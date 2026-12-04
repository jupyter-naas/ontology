import React from "react";
import clsx from "clsx";
import {useNavbarMobileSidebar} from "@docusaurus/theme-common/internal";
import {CloseIcon} from "@theme/Navbar/Icons";
import styles from "../styles.module.css";

// Drawer header after docs.naas.ai's mobile menu: "Browse docs" and a square
// close button. The theme toggle stays in the header bar.
export default function NavbarMobileSidebarHeader() {
  const mobileSidebar = useNavbarMobileSidebar();
  return (
    <div className={clsx("navbar-sidebar__brand", styles.header)}>
      <span className={styles.title}>Browse docs</span>
      <button
        type="button"
        onClick={() => mobileSidebar.toggle()}
        className={styles.close}
        aria-label="Close navigation menu">
        <CloseIcon className={styles.closeIcon} />
      </button>
    </div>
  );
}
