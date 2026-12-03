'use client';
import { useEffect, useMemo } from 'react';
import { haptic, sfx } from '@/lib/sfx';
import { useStore } from '@/lib/store';

const PRESSABLE = 'button, a[href], [role="tab"], [role="radio"], [role="checkbox"], summary, input[type="checkbox"], input[type="radio"]';
/** Controls that get a star pop when pressed: buttons, chips, answer choices and tabs (not plain text links). */
const POPPABLE = 'button, [role="tab"], [role="radio"], [role="checkbox"], .btn, .btn-primary, .btn-ghost, .chip';

/**
 * A few gold stars that pop out from the press point and fade, in pure DOM so it costs nothing to React.
 * Bigger on main buttons and answer choices. Off when the student turns on Reduce motion, or the device asks for it.
 */
function starPop(x: number, y: number, big: boolean) {
  const n = big ? 8 : 5;
  const wrap = document.createElement('div');
  wrap.className = 'star-pop';
  wrap.setAttribute('aria-hidden', 'true');
  wrap.style.left = `${x}px`; wrap.style.top = `${y}px`;
  for (let i = 0; i < n; i++) {
    const s = document.createElement('span');
    const ang = (i / n) * Math.PI * 2 + Math.random() * 0.6;
    const dist = (big ? 34 : 22) + Math.random() * (big ? 20 : 12);
    s.style.setProperty('--dx', `${Math.cos(ang) * dist}px`);
    s.style.setProperty('--dy', `${Math.sin(ang) * dist}px`);
    s.style.setProperty('--sz', `${(big ? 12 : 9) + Math.random() * 5}px`);
    s.style.animationDelay = `${Math.random() * 40}ms`;
    wrap.appendChild(s);
  }
  document.body.appendChild(wrap);
  window.setTimeout(() => wrap.remove(), 750);
}

/**
 * Press feedback: a quiet sound and a tiny vibration on phones (both off when the student turns sound off), and a
 * small star pop on buttons, chips and answer choices (off with Reduce motion).
 */
export function SoftFeel() {
  useEffect(() => {
    const down = (e: PointerEvent) => {
      if (e.button !== 0) return;
      const el = (e.target as Element | null)?.closest?.(PRESSABLE) as HTMLElement | null;
      if (!el || (el as HTMLButtonElement).disabled || el.getAttribute('aria-disabled') === 'true') return;
      if (!el.closest('[data-silent]')) { sfx('tap'); haptic(); }
      const reduced = useStore.getState().settings.reducedMotion || window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
      if (!reduced && !el.closest('[data-no-pop]') && el.matches(POPPABLE)) {
        const big = el.matches('.btn-primary, [role="radio"], [data-testid^="choice"]');
        starPop(e.clientX, e.clientY, big);
      }
    };
    document.addEventListener('pointerdown', down, { capture: true, passive: true });
    return () => document.removeEventListener('pointerdown', down, { capture: true });
  }, []);
  return null;
}

/** The quiet backdrop behind the app: softly twinkling stars on a flat background. */
export function Backdrop() {
  const reduced = useStore((s) => s.settings.reducedMotion);
  // fixed, deterministic star positions (no layout shift between renders)
  const stars = useMemo(() => {
    let seed = 7;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
    return Array.from({ length: 64 }, () => ({ x: rnd() * 100, y: rnd() * 100, s: rnd() < 0.15 ? 2.4 : rnd() < 0.5 ? 1.6 : 1.1, d: rnd() * 6, t: 3 + rnd() * 5 }));
  }, []);
  return (
    <div className={`backdrop ${reduced ? 'backdrop-still' : ''}`} aria-hidden data-testid="backdrop">
      {stars.map((st, i) => <span key={i} className="star" style={{ left: `${st.x}%`, top: `${st.y}%`, width: st.s, height: st.s, animationDelay: `${st.d}s`, animationDuration: `${st.t}s` }} />)}
    </div>
  );
}

/** A small burst of sparkles, for the moment an answer is right. */
export function Sparkles({ fire }: { fire: number }) {
  if (!fire) return null;
  return (
    <span className="sparkles" key={fire} aria-hidden>
      {Array.from({ length: 10 }, (_, i) => <span key={i} style={{ ['--a' as string]: `${i * 36}deg`, ['--d' as string]: `${18 + (i % 3) * 8}px` }} />)}
    </span>
  );
}
