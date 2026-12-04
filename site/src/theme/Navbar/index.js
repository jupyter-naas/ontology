import React, {useEffect, useRef} from 'react';
import Navbar from '@theme-original/Navbar';
import AnnouncementBar from '@theme-original/AnnouncementBar';

// The announcement bar ("Work in Progress") sticks right under the navbar.
// Its height (0 once closed) goes to --site-banner-height, which offsets what
// sticks under the navbar: doc sidebar, TOC, anchors (src/css/custom.css).
export default function NavbarWrapper(props) {
  const ref = useRef(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof ResizeObserver === 'undefined') return undefined;
    const root = document.documentElement;
    const write = () => root.style.setProperty('--site-banner-height', `${el.offsetHeight}px`);
    write();
    const observer = new ResizeObserver(write);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  return (
    <>
      <Navbar {...props} />
      <div ref={ref} className="site-banner">
        <AnnouncementBar />
      </div>
    </>
  );
}
