import React from 'react';
import Navbar from '@theme-original/Navbar';
import AnnouncementBar from '@theme-original/AnnouncementBar';

// The announcement bar ("Work in Progress") right under the navbar: it
// scrolls away with the page while the navbar stays at the top.
export default function NavbarWrapper(props) {
  return (
    <>
      <Navbar {...props} />
      <AnnouncementBar />
    </>
  );
}
