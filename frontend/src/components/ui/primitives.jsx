// Frontend: the design primitives.
//
// food's, through art, so the apps look like one product. Only the ones this
// app uses so far are here; a later module copies the next one from art or
// food rather than inventing its own.
//
// Two rules hold for every component in this file:
//   - every colour is a semantic token (index.css, theme-tokens.test.js);
//   - `className` EXTENDS the base classes, it never replaces them.
import { Link } from 'react-router-dom'

import { cx } from '../../lib/cx'

export const FOCUS_RING =
  'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-1 focus-visible:ring-offset-canvas'

// Four kinds, media's set. `primary` is the one action a screen is for;
// `outline` everything else; `danger` destroys; `ghost` sits inside a row.
const BUTTON_KINDS = {
  primary: 'border border-brand bg-brand text-on-brand hover:border-brand-hover hover:bg-brand-hover',
  outline: 'border border-border-strong bg-surface text-text hover:border-text',
  danger: 'border border-danger bg-surface text-danger hover:bg-danger hover:text-on-brand',
  ghost: 'border border-transparent text-text-muted hover:bg-surface-2 hover:text-text',
}

const BUTTON_SIZES = {
  sm: 'px-2.5 py-1 text-xs',
  md: 'px-3.5 py-1.5 text-sm',
}

// A link that looks like a button. It navigates rather than submits, so it is
// an <a>: it opens in a new tab like any other link.
export function LinkButton({ kind = 'outline', size = 'md', className, ...rest }) {
  return (
    <Link
      className={cx(
        'inline-flex items-center justify-center gap-1.5 rounded-md font-medium transition-colors',
        FOCUS_RING,
        BUTTON_SIZES[size] || BUTTON_SIZES.md,
        BUTTON_KINDS[kind] || BUTTON_KINDS.outline,
        className,
      )}
      {...rest}
    />
  )
}

// A titled block in a single reading column: a serif heading on a ruled line,
// the way a notebook page is divided. `actions` sits at the right end of the
// rule. The heading level is a prop because a section under a page's h1 is an
// h2, and one inside a dialog may be an h3.
export function Section({ title, actions, as: Heading = 'h2', className, children, ...rest }) {
  return (
    <section className={cx('space-y-3', className)} {...rest}>
      {title || actions ? (
        <div className="flex items-baseline gap-3">
          {title ? (
            <Heading className="shrink-0 text-lg font-bold text-text">{title}</Heading>
          ) : null}
          <span aria-hidden="true" className="flex-1 translate-y-[-0.2em] border-t border-border" />
          {actions ? <div className="flex shrink-0 items-center gap-2">{actions}</div> : null}
        </div>
      ) : null}
      {children}
    </section>
  )
}
