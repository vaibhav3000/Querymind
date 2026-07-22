
# Structural changes I would make

## 1) Reduce overall vertical looseness

The landing page still has too much “breathe everywhere” energy.

That sounds good in theory, but in practice it makes sections feel unfinished.

### Use this rhythm

* Hero: spacious and dramatic
* Pipeline: medium-spacious, more framed
* Trust: tighter, proof-driven
* FAQ: boxed and contained
* Footer: dense and monumental

Do not let every section breathe the same amount.

---

## 2) Make the whole page feel framed

Agnost and Endex both feel like every major section has a boundary.

Your page still has too many areas that feel like they are floating on a canvas.

### Fix with:

* subtle container borders
* clearer section panels
* stronger radius hierarchy
* faint tonal shifts between zones

### Good border approach

```css
border: 1px solid rgba(20, 20, 20, 0.06);
```

For stronger panels:

```css
border: 1px solid rgba(20, 20, 20, 0.08);
```

### Good shadow approach

```css
shadow-[0_8px_30px_rgba(0,0,0,0.02)]
shadow-[0_16px_50px_rgba(0,0,0,0.04)]
```

Keep it subtle.
Do not make it look like shadow-based neumorphism.

---

## 3) Establish a real radius hierarchy

This is still missing discipline.

### Suggested radii

* hero input: `rounded-2xl`
* large editorial cards: `rounded-[32px]`
* workspace cards: `rounded-xl`
* buttons: `rounded-lg` or `rounded-[10px]`
* footer elements: minimal radius

Do not use the same rounding everywhere.

Uniform radii make the UI feel templated.

---

## 4) Tighten the typography scale

You said you like the serif used in the pipeline heading and workspace.

Good.
That is the right family direction.

### But the issue now is scale, not font choice

Some body text is still too small and too soft.

### Fix

* make body text slightly larger
* increase line-height a bit
* make labels more confident
* use less opacity reduction on important copy
* keep body sans readable, not faint

### In plain terms

The typography should feel:

* clear
* deliberate
* premium
* not tiny
* not academic
* not washed out

---

## 5) Stop over-dividing proof content

Agnost and Endex do not scatter proof across too many tiny surfaces.

Your trust layer and workspace are both at risk of doing that.

### Better pattern

Use:

* one main narrative block
* one supporting metrics row
* one collapsible technical detail block

That is enough.

If you keep splitting things further, the page becomes “component rich” but not “product strong.”

---

# Style directions I would use

## For the display serif

Use one high-contrast editorial serif across the landing page.

The vibe you are heading toward is closer to:

* Canela-like
* Noe Display-like
* Editorial New-like
* Cormorant/Playfair if you need an accessible proxy

### Use it for:

* hero headlines
* pipeline headline
* trust headline
* FAQ headline
* footer brand wordmark

### Do not use it for:

* sidebar
* buttons
* code
* metadata
* answer bullets
* workspace labels

---

## For the functional sans

Use a modern neutral sans.

Good direction:

* Inter
* Geist
* IBM Plex Sans if you want more editorial utility

### Use it for:

* body text
* sidebar
* cards
* inputs
* buttons
* accordion text
* evidence metadata

---

## For code / query blocks

Use mono only for:

* ES|QL
* query metadata
* execution stats
* source identifiers

That will preserve the product’s technical credibility.

---

# Exact implementation priorities

## Priority 1 - unify the section language

Every section should feel like one system.

### That means:

* same border family
* same shadow family
* same radius hierarchy
* same spacing logic
* same typography split

---

## Priority 2 - make the trust layer more architected

This is the most likely place to make the page feel serious.

### Do this:

* stronger visual anchor
* fewer bullets
* more proof
* collapsible technical panel
* metadata strip with real weight

---

## Priority 3 - make FAQ boxed and contained

This section should feel like an editorial module, not a support page.

### Do this:

* one outer container
* tighter accordion rows
* no detached CTA strip
* direct trust-focused CTA language

---

## Priority 4 - make the pipeline section less equal

The third card should dominate.

### Do this:

* darker card 3
* larger mockup area
* less text
* stronger visual weight

---

## Priority 5 - make the footer monumental

The footer should be a closing signature.

### Do this:

* raise the wordmark
* increase opacity a bit
* crop it intentionally
* keep it architectural

---

# Brutal final verdict

You are no longer in “broken UI” territory.

You are in **polish and discipline territory**.

But the page still needs:

* more hierarchy
* less softness
* more containment
* stronger proof composition
* a more disciplined surface system

If you want the Agnost / Endex feel, stop thinking in terms of “section design” and start thinking in terms of:

```text
one editorial system
one proof system
one workspace system
one footer system
```
