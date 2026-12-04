import React from "react";
import {useThemeConfig} from "@docusaurus/theme-common";
import {
  splitNavbarItems,
  useNavbarMobileSidebar,
} from "@docusaurus/theme-common/internal";
import NavbarItem from "@theme/NavbarItem";
import styles from "../styles.module.css";

// The section tabs, as one wrapping row of links (docs.naas.ai mobile menu).
// Right-side navbar items are reachable from the header bar itself.
export default function NavbarMobilePrimaryMenu() {
  const mobileSidebar = useNavbarMobileSidebar();
  const [leftItems] = splitNavbarItems(useThemeConfig().navbar.items);
  return (
    <ul className={styles.tabs}>
      {leftItems.map((item, i) => (
        <NavbarItem
          mobile
          {...item}
          onClick={() => mobileSidebar.toggle()}
          key={i}
        />
      ))}
    </ul>
  );
}
