import { describe, expect, it } from 'vitest'

import { activeSection } from './nav'

describe('activeSection', () => {
  it('marks the home section on the home page', () => {
    expect(activeSection('/')).toBe('home')
  })

  it('marks nothing on a path no section claims', () => {
    // The mirror: `/` is a prefix of every path, and a match on it would mark
    // home active on every page there is.
    expect(activeSection('/nowhere')).toBeNull()
  })
})
