import React, {useEffect, useId, useRef, useState} from "react";
import clsx from "clsx";
import Link from "@docusaurus/Link";
import {
  CheckIcon,
  ChevronDownIcon,
  ExternalLinkIcon,
} from "@theme/Navbar/Icons";
import styles from "./styles.module.css";

// Same surfaces as docs.naas.ai's ProductSwitcher (naas_docs/src/lib/products.ts),
// plus this site. The ABI Platform row links back to docs.naas.ai.
const CURRENT_PRODUCT = "ontology";

const PRODUCTS = [
  {
    id: "abi-platform",
    label: "ABI Platform",
    description: "Open platform guides, architecture, and API.",
    href: "https://docs.naas.ai",
    external: true,
  },
  {
    id: "ontology",
    label: "Ontology",
    description: "BFO, CCO and ABI classes and properties.",
    href: "/",
  },
  {
    id: "console",
    label: "NaasAI Console",
    description: "NaasAI compute and data.",
    comingSoon: true,
  },
];

function ProductMenuItem({product, isActive, onSelect}) {
  const className = clsx(styles.item, isActive && styles.itemActive);
  const body = (
    <>
      <span className={styles.itemText}>
        <span className={styles.itemTitle}>
          <span className={styles.itemLabel}>{product.label}</span>
          {product.comingSoon && (
            <span className={styles.soon}>Coming soon</span>
          )}
          {product.external && (
            <ExternalLinkIcon className={styles.externalIcon} />
          )}
        </span>
        <span className={styles.itemDescription}>{product.description}</span>
      </span>
      {isActive && <CheckIcon className={styles.check} />}
    </>
  );

  if (product.comingSoon || !product.href) {
    return (
      <span
        role="menuitem"
        aria-disabled="true"
        className={clsx(className, styles.itemDisabled)}
        title="Coming soon">
        {body}
      </span>
    );
  }

  if (product.external) {
    return (
      <a
        href={product.href}
        role="menuitem"
        className={className}
        onClick={onSelect}
        target="_blank"
        rel="noopener noreferrer">
        {body}
      </a>
    );
  }

  return (
    <Link
      to={product.href}
      role="menuitem"
      className={className}
      onClick={onSelect}
      aria-current={isActive ? "page" : undefined}>
      {body}
    </Link>
  );
}

export default function ProductSwitcher({className}) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef(null);
  const triggerRef = useRef(null);
  const menuId = useId();
  const current = PRODUCTS.find((product) => product.id === CURRENT_PRODUCT);

  useEffect(() => {
    if (!open) {
      return undefined;
    }
    function onPointerDown(event) {
      if (rootRef.current && !rootRef.current.contains(event.target)) {
        setOpen(false);
      }
    }
    function onKeyDown(event) {
      if (event.key === "Escape") {
        setOpen(false);
        triggerRef.current?.focus();
      }
    }
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  return (
    <div ref={rootRef} className={clsx(styles.root, className)}>
      <button
        ref={triggerRef}
        type="button"
        id={`${menuId}-trigger`}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((value) => !value)}
        className={clsx(styles.trigger, open && styles.triggerOpen)}>
        <span className={styles.triggerLabel}>{current.label}</span>
        <ChevronDownIcon
          className={clsx(styles.chevron, open && styles.chevronOpen)}
        />
      </button>
      {open && (
        <div
          id={menuId}
          role="menu"
          aria-labelledby={`${menuId}-trigger`}
          className={styles.menu}>
          {PRODUCTS.map((product) => (
            <ProductMenuItem
              key={product.id}
              product={product}
              isActive={product.id === CURRENT_PRODUCT}
              onSelect={() => setOpen(false)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
