import React from "react";
import {useThemeConfig} from "@docusaurus/theme-common";
import ReportIssue from "@theme/Footer/ReportIssue";
import {
  GithubIcon,
  LinkedinIcon,
  TwitterIcon,
  YoutubeIcon,
} from "@theme/Navbar/Icons";
import styles from "./styles.module.css";

// One line under the page, after docs.naas.ai's Footer.tsx: copyright on the
// left, "Report an issue", text links and icon links on the right. Links come
// from themeConfig.footer.links (site/config/footer.js); a link with an `icon`
// renders as an icon-only link labelled by its `label`.

const ICONS = {
  github: GithubIcon,
  x: TwitterIcon,
  linkedin: LinkedinIcon,
  youtube: YoutubeIcon,
};

function FooterLink({href, label, children, ...rest}) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className={styles.link}
      {...rest}>
      {children ?? label}
    </a>
  );
}

function Footer() {
  const {footer} = useThemeConfig();
  if (!footer) {
    return null;
  }
  const links = footer.links ?? [];
  const textLinks = links.filter((link) => !link.icon);
  const iconLinks = links.filter((link) => link.icon && ICONS[link.icon]);

  return (
    <footer className={styles.footer}>
      <div className={styles.inner}>
        {footer.copyright && <p className={styles.copyright}>{footer.copyright}</p>}
        <nav aria-label="Footer" className={styles.nav}>
          <ReportIssue className={styles.link} />
          {textLinks.map((link) => (
            <FooterLink key={link.label} href={link.href} label={link.label} />
          ))}
          {iconLinks.length > 0 && (
            <span className={styles.social}>
              {iconLinks.map((link) => {
                const Icon = ICONS[link.icon];
                return (
                  <FooterLink
                    key={link.label}
                    href={link.href}
                    aria-label={link.label}
                    title={link.label}>
                    <Icon className={styles.icon} />
                  </FooterLink>
                );
              })}
            </span>
          )}
        </nav>
      </div>
    </footer>
  );
}

export default React.memo(Footer);
