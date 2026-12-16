// Frontend: the page frame - navigation and the content column.
//
// art's frame (food's): a top bar on a desktop and a bar fixed to the bottom of
// the screen on a phone, where the thumb reaches. The main column is padded by
// the bar's height (and the phone's safe area) so the bar never covers the
// last line of a page. art's timer chip is not carried: this app has no timer.
//
// The phone's bar gives every entry the same width but never less than fits
// its label (3.5rem: three characters and their padding); once the entries
// outgrow the screen it scrolls sideways, with no scrollbar drawn, and the
// active entry is scrolled into view.
//
// The active section is marked with aria-current="page" and styled from that
// attribute, so what a screen reader announces and what the eye sees cannot
// disagree. See lib/nav.js for the match.
import { useEffect, useRef } from 'react'
import { Link, Outlet, useLocation } from 'react-router-dom'

import { activeSection, SECTIONS } from '../../lib/nav'

function NavItems({ active, className }) {
  return SECTIONS.map((section) => (
    <Link
      key={section.key}
      to={section.to}
      aria-current={active === section.key ? 'page' : undefined}
      className={className}
    >
      {section.label}
    </Link>
  ))
}

export default function Layout() {
  const { pathname } = useLocation()
  const active = activeSection(pathname)
  const bottomBar = useRef(null)

  // Keep the active entry visible when the bar scrolls. Optional calls:
  // jsdom has no scrollIntoView.
  useEffect(() => {
    bottomBar.current
      ?.querySelector('[aria-current="page"]')
      ?.scrollIntoView?.({ block: 'nearest', inline: 'nearest' })
  }, [active])

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 hidden border-b border-border bg-canvas/95 backdrop-blur md:block">
        <div className="mx-auto flex max-w-5xl items-center gap-4 px-6 py-3">
          <nav aria-label="主要" className="flex items-center gap-8">
            <Link
              to="/"
              className="font-display text-2xl font-bold leading-none text-brand"
              aria-label="首頁"
            >
              健
            </Link>
            <div className="flex items-center gap-1">
              <NavItems
                active={active}
                className="rounded-md px-3 py-1.5 font-display text-[0.95rem] text-text-muted transition-colors hover:text-text aria-[current=page]:bg-brand-soft aria-[current=page]:text-brand"
              />
            </div>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 pt-5 pb-[calc(4.5rem+env(safe-area-inset-bottom))] md:px-6 md:pt-8 md:pb-12">
        <Outlet />
      </main>

      <nav
        ref={bottomBar}
        aria-label="主要"
        className="fixed inset-x-0 bottom-0 z-30 flex overflow-x-auto border-t border-border bg-surface/95 pb-[env(safe-area-inset-bottom)] backdrop-blur [scrollbar-width:none] md:hidden"
      >
        <NavItems
          active={active}
          className="relative min-w-14 flex-1 shrink-0 whitespace-nowrap px-1 py-3 text-center font-display text-base text-text-muted aria-[current=page]:text-brand aria-[current=page]:before:absolute aria-[current=page]:before:inset-x-4 aria-[current=page]:before:top-0 aria-[current=page]:before:h-0.5 aria-[current=page]:before:rounded-full aria-[current=page]:before:bg-brand"
        />
      </nav>
    </div>
  )
}
