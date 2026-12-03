import React from "react";
import clsx from "clsx";
import {useLocation} from "@docusaurus/router";
import useDocusaurusContext from "@docusaurus/useDocusaurusContext";
import {MessageWarningIcon} from "@theme/Navbar/Icons";
import styles from "./styles.module.css";

// "Report an issue" link, after docs.naas.ai's ReportIssue (PageChrome.tsx):
// opens a new issue on jupyter-naas/ontology, pre-filled with the page title
// and URL. Rendered in the footer of every page; the doc page template can
// also place it (e.g. under the table of contents, as docs.naas.ai does) with
// `import ReportIssue from "@theme/Footer/ReportIssue"`.

const ISSUES_URL = "https://github.com/jupyter-naas/ontology/issues/new";

/** @param {string} title @param {string} pageUrl */
export function reportIssueHref(title, pageUrl) {
  const params = new URLSearchParams({
    title: `Docs: ${title}`,
    body: `Page: ${pageUrl}\n\nWhat is wrong or missing:\n`,
  });
  return `${ISSUES_URL}?${params.toString()}`;
}

/** The page title without the " | {site title}" suffix. */
function currentPageTitle(siteTitle) {
  const title = document.title || "";
  const suffix = ` | ${siteTitle}`;
  return title.endsWith(suffix) ? title.slice(0, -suffix.length) : title;
}

/**
 * @param {{title?: string, className?: string}} props `title` defaults to the
 * document title at click time (the server-rendered href uses the path).
 */
export default function ReportIssue({title, className}) {
  const {siteConfig} = useDocusaurusContext();
  const {pathname} = useLocation();
  const pageUrl = `${siteConfig.url}${pathname}`;

  // Fill in the real page title just before the link is followed (click,
  // middle click or keyboard), once the page's <title> is known.
  const refresh = title
    ? undefined
    : (event) => {
        const pageTitle = currentPageTitle(siteConfig.title) || pathname;
        event.currentTarget.href = reportIssueHref(pageTitle, pageUrl);
      };

  return (
    <a
      className={clsx(styles.report, className)}
      href={reportIssueHref(title || pathname, pageUrl)}
      target="_blank"
      rel="noopener noreferrer"
      onMouseDown={refresh}
      onKeyDown={refresh}
      onFocus={refresh}>
      <MessageWarningIcon className={styles.icon} />
      Report an issue
    </a>
  );
}
