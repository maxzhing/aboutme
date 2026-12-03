/**
 * Equivalent expressions (equiv), brought to the Stellify question standard as patches (same ids).
 * Medium questions keep their content, with the mistake behind each wrong choice, a review and an independent check
 * recorded. Hard tiers that already worked with constants in an identity (the College Board form "… = ax² + bx + c,
 * where a, b and c are constants") keep their content and record their topics and twist. Hard tiers that used only
 * numbers ("which is equivalent to …?") were rebuilt around a constant that must be found from a condition, with an
 * extra final step; m-equiv-12 also loses its NOT wording. Every `check` recomputes the answer from scratch and, where
 * it can, confirms that each wrong choice is what its recorded mistake produces.
 */
import type { RawQuestion } from '@/lib/types';
import { near, r, roots } from '../kit';

type Patch = Partial<RawQuestion> & { id: string };
const REVIEWED = '2026-12-03';
const teacher = (s: string) => ({ teacher: `AI teacher pass (Stellify): ${s}`, bias: 'AI bias and clarity pass (Stellify): neutral everyday or school context, no regional, cultural or income assumptions, plain wording with no double negatives.', date: REVIEWED });
/** Do two expressions agree at several sample points? */
const eqv = (f: (x: number) => number, g: (x: number) => number, xs = [1.5, 2.5, 3.7, 5, 7.2]) => xs.every((x) => near(f(x), g(x)));

export const EQUIV_STD: Patch[] = [
  // ---- medium: content kept, evidence recorded ----
  {
    id: 'm-equiv-01',
    meta: { mistakes: ['Swaps the signs in the factors, which flips the sign of the middle term.', null, 'Uses the factors 6x and x, which give the wrong middle term, −19x.', 'Uses −5 and 4 as the constants, which give a middle term of +2x.'], review: teacher('(3x + 4)(2x − 5) = 6x² − 15x + 8x − 20 = 6x² − 7x − 20.') },
  },
  {
    id: 'm-equiv-02',
    meta: { mistakes: ['Leaves out the middle term of (3x − 2)², writing 9x² + 4.', 'Uses −6x as the middle term, forgetting the factor 2 in −2ab.', 'Subtracts 1 instead of adding it when distributing the minus sign over x² − 1.', null], review: teacher('9x² − 12x + 4 − (x² − 1) = 8x² − 12x + 5.') },
  },
  {
    id: 'm-c-equiv-01',
    why: [
      r`$3(2x - 3)^2 = 12x^2 - 36x + 27$: it has a middle term, and its constant is $+27$, not $-27$.`,
      r`Correct. Factor out 3, then use the difference of squares: $3(4x^2 - 9) = 3(2x - 3)(2x + 3)$.`,
      r`$(4x - 3)(3x + 9) = 12x^2 + 27x - 27$: its outer and inner products do not cancel, leaving an extra $27x$ term.`,
      r`$3(4x - 9)(x + 1) = 12x^2 - 15x - 27$: its outer and inner products do not cancel, leaving a $-15x$ term.`,
    ],
    meta: { mistakes: ['Writes the difference of squares as a perfect square, 3(2x − 3)².', null, 'Chooses factors whose outer and inner products do not cancel, leaving 27x.', 'Uses 4x − 9 and x + 1, whose product has a middle term, −15x.'], review: teacher('3(2x − 3)(2x + 3) = 3(4x² − 9) = 12x² − 27.') },
  },
  {
    id: 'm-equiv-n1',
    meta: { mistakes: ['Forgets to distribute the minus sign, adding −4x and keeping −6.', 'Distributes the minus sign to −4x but not to −6.', 'Adds the two polynomials instead of subtracting.', null], review: teacher('2x² − 5x + 3 − x² + 4x + 6 = x² − x + 9.') },
  },
  {
    id: 'm-equiv-n4',
    meta: { mistakes: ['Uses the factor with the wrong sign, 3x + 2 instead of 3x − 2.', 'Flips the sign of the factor x + 4.', 'Pairs 3x + 4 with x − 2, which gives the wrong middle term.', null], review: teacher('(3x − 2)(x + 4) = 3x² + 12x − 2x − 8 = 3x² + 10x − 8.') },
  },
  {
    id: 'm-equiv-n8',
    why: [
      r`This leaves out the $-8x$ term, which comes from multiplying $4 \cdot (-2x)$; the $x$ terms are $3x - 8x = -5x$.`,
      r`This leaves out the $4x^2$ term, which comes from multiplying $4 \cdot x^2$; the $x^2$ terms are $-2x^2 + 4x^2 = 2x^2$.`,
      r`This makes the constant negative, but the only constant product is $4 \cdot 3 = +12$.`,
      r`Correct. Every term of one factor multiplies every term of the other, and like terms combine to $x^3 + 2x^2 - 5x + 12$.`,
    ],
    meta: { mistakes: ['Forgets the −8x term from 4 · (−2x).', 'Forgets the 4x² term from 4 · x².', 'Makes the constant negative, a sign slip in 4 · 3.', null], review: teacher('x³ − 2x² + 3x + 4x² − 8x + 12 = x³ + 2x² − 5x + 12.') },
  },
  {
    id: 'm-equiv-n14',
    meta: { mistakes: ['Expands the expression and gets the sign of the constant wrong.', 'Makes a sign error distributing −2, getting +6x instead of −6x.', null, 'Changes the common factor 3x − 5 to 3x + 5.'], review: teacher('(4x − 2)(3x − 5) = 2(2x − 1)(3x − 5), which expands to 12x² − 26x + 10.') },
  },
  {
    id: 'm-equiv-n20',
    meta: { mistakes: [null, 'Adds the coefficients 3 and 2 instead of multiplying them.', 'Multiplies the exponents instead of adding them.', 'Forgets the y in the first factor.'], review: teacher('3 · 2 = 6, x² · x = x³ and y · y³ = y⁴.') },
  },
  {
    id: 'm-equiv-n26',
    why: [
      r`This distributes $-3$ over $-4$ as $-12$ instead of $+12$, so the constant becomes $-15 - 12 = -27$.`,
      r`This makes the constant positive, but $-15 + 12 = -3$, since the 15 is larger than the 12.`,
      r`Correct. $10x - 3x = 7x$ and $-15 + 12 = -3$.`,
      r`This adds $3x$ instead of subtracting it: $-3(x - 4)$ contributes $-3x$, so the $x$ terms are $10x - 3x$.`,
    ],
    meta: { mistakes: ['Distributes −3 over −4 as −12 instead of +12.', 'Makes the constant positive, a sign slip in −15 + 12.', null, 'Adds 3x instead of subtracting it.'], review: teacher('10x − 15 − 3x + 12 = 7x − 3.') },
  },

  // ---- hard tiers: content kept, topics and twist recorded ----
  {
    id: 'm-equiv-05',
    meta: { concepts: ['completing the square', 'matching an identity with constants'], twist: 'After adding 25 inside the square, the student must subtract it outside and combine with 7.', review: teacher('(x − 5)² − 18 = x² − 10x + 7.') },
  },
  {
    id: 'm-equiv-06',
    meta: { concepts: ['expanding a product of binomials with constants', 'matching coefficients', 'solving for constants'], twist: 'After finding a = 5 and b = 4 from the outer terms, the student must use them in the middle coefficient, 6 − ab.', review: teacher('(5x + 3)(2x − 4) = 10x² − 14x − 12.') },
  },
  {
    id: 'm-equiv-09',
    meta: { concepts: ['polynomial division with a remainder', 'clearing denominators', 'matching coefficients'], twist: 'After clearing the denominator, the student must add the remainder 4 to the constant 6.', review: teacher('(x − 3)(x − 2) + 4 = x² − 5x + 10.') },
  },
  {
    id: 'm-equiv-11',
    meta: { concepts: ['dividing powers with the same base', 'the difference of squares', 'substitution'], twist: 'After writing a² − b² = 16, the student must factor it and substitute a − b = 2.', review: teacher('a = 5 and b = 3 give a − b = 2, a² − b² = 16 and a + b = 8.') },
  },
  {
    id: 'm-equiv-13',
    meta: { concepts: ['adding rational expressions', 'clearing denominators', 'choosing values to isolate a constant'], twist: 'After clearing denominators, the student must choose x = 1 to remove b and solve for a.', review: teacher('4/(x − 1) + 3/(x + 2) = (7x + 5)/((x − 1)(x + 2)).') },
  },
  {
    id: 'm-x-equiv-02',
    meta: { concepts: ['factoring a quadratic', 'zeros of a polynomial and its factors', 'solving for constants'], twist: 'The student must see that x = 1 alone already gives a + b, without solving for a and b.', review: teacher('x⁴ − 5x² + 4 = (x − 1)(x + 1)(x − 2)(x + 2), and a + b = −1.') },
  },
  {
    id: 'm-c-equiv-03',
    why: [
      r`25 is $k^2$; it forgets the $-4$ outside the square, so the constant is $25 - 4$.`,
      r`29 adds 4 to $k^2 = 25$ instead of subtracting it; the $-4$ is outside the square.`,
      r`Correct. Check: $(x - 5)^2 - 4 = x^2 - 10x + 21$.`,
      r`5 is the value of $k$, the number inside the square, not the constant term $c$.`,
    ],
    meta: { concepts: ['vertex form of a quadratic', 'matching coefficients', 'solving for constants'], twist: 'After finding k = 5 from the x terms, the student must compute c = k² − 4.', mistakes: ['Forgets the −4 outside the square, answering k² = 25.', 'Adds 4 instead of subtracting it.', null, 'Answers k = 5 instead of c.'], review: teacher('(x − 5)² − 4 = x² − 10x + 21.') },
  },
  {
    id: 'm-equiv-n3',
    meta: { concepts: ['the difference of squares', 'simplifying a rational expression', 'matching coefficients'], twist: 'After canceling x − 4, the student must read both a and b and add them.', review: teacher('(x² − 16)/(x − 4) = x + 4 for x ≠ 4, so a + b = 5.') },
  },
  {
    id: 'm-equiv-n5',
    why: [
      r`Correct. $a = 2$ and $b = -3$, since $4x^2 - 12x + 9 = (2x - 3)^2$.`,
      r`$-3$ is the value of $b$ alone; the question asks for the product $ab = 2(-3)$.`,
      r`6 drops the sign of $b$; the perfect square is $(2x - 3)^2$, not $(2x + 3)^2$.`,
      r`9 is the constant term of the trinomial, $b^2$, not $ab$.`,
    ],
    meta: { concepts: ['perfect square trinomials', 'the difference of squares', 'reading constants from a factored form'], twist: 'After grouping the first three terms as (2x − 3)², the student must factor a difference of squares and multiply a and b.', mistakes: [null, 'Answers b = −3 alone instead of the product ab.', 'Drops the sign of b, using (2x + 3)².', 'Uses the constant term b² = 9 instead of ab.'], review: teacher('(2x − 3 − y)(2x − 3 + y) = 4x² − 12x + 9 − y², so ab = −6.') },
  },
  {
    id: 'm-equiv-n6',
    meta: { concepts: ['expanding a squared binomial', 'matching coefficients'], twist: 'After expanding, the student must multiply the 9 by 3 before solving 27 + c = 5.', review: teacher('3(x + 3)² − 22 = 3x² + 18x + 5.') },
  },
  {
    id: 'm-equiv-n10',
    meta: { concepts: ['squaring a binomial with a constant', 'matching coefficients', 'solving for constants'], twist: 'After finding k = −5 from the x terms, the student must square it to get m.', review: teacher('(2x − 5)² = 4x² − 20x + 25.') },
  },
  {
    id: 'm-equiv-n12',
    meta: { concepts: ['division with a remainder', 'rewriting a rational expression'], twist: 'After writing 6x + 11 as 3(2x + 3) plus a remainder, the student must find the remainder.', review: teacher('3 + 2/(2x + 3) = (6x + 11)/(2x + 3).') },
  },
  {
    id: 'm-equiv-n13',
    meta: { concepts: ['the difference of squares', 'solving a system of linear equations', 'sums of squares'], twist: 'After finding a + b = 18, the student must solve for a and b (or use an identity) to get a² + b².', mistakes: ['Answers the given a² − b² instead of a² + b².', 'Adds a² − b² and a + b, which are not parts of a² + b².', null, 'Answers (a + b)², forgetting to subtract the cross term 2ab.'], review: teacher('a = 11 and b = 7: 121 − 49 = 72, 11 − 7 = 4 and 121 + 49 = 170.') },
  },
  {
    id: 'm-equiv-n15',
    meta: { concepts: ['perfect square trinomials', 'signs in a squared binomial', 'reading constants'], twist: 'After matching the square, the student must use the negative middle term to choose b = −5.', review: teacher('(3x − 5)² = 9x² − 30x + 25, so a + b = −2.') },
  },
  {
    id: 'm-equiv-n17',
    meta: { concepts: ['properties of exponents', 'rewriting a base as a power', 'substitution'], twist: 'After writing 4^a as (2^a)², the student must multiply by the extra factor of 4.', review: teacher('a = log₂ 5 gives 4^(a + 1) = 100.') },
  },
  {
    id: 'm-equiv-n19',
    why: [
      r`$-16$ is the constant term $c$; the question asks for $b$, the coefficient of $x$.`,
      r`1 adds $-4x$ instead of subtracting it: $5x + (-4x)$.`,
      r`5 is the $x$ coefficient of the first product only; the square must still be subtracted.`,
      r`Correct. $5x - (-4x) = 9x$.`,
    ],
    meta: { concepts: ['expanding products of binomials', 'squaring a binomial', 'subtracting polynomials'], twist: 'After expanding both parts, the student must distribute the minus sign to every term of the square.', mistakes: ['Answers the constant term c instead of b.', 'Forgets to distribute the minus sign to −4x.', 'Uses only the first product, forgetting to subtract the square.', null], review: teacher('2x² + 5x − 12 − (x² − 4x + 4) = x² + 9x − 16.') },
  },
  {
    id: 'm-equiv-n21',
    meta: { concepts: ['the difference of squares', 'simplifying rational expressions', 'matching coefficients'], twist: 'After simplifying each fraction, the student must add them and then add a and b.', review: teacher('(x − 3) + (x + 2) = 2x − 1, so a + b = 1.') },
  },
  {
    id: 'm-equiv-n23',
    meta: { concepts: ['multiplying polynomials', 'matching coefficients', 'solving for constants'], twist: 'After finding a from the x² terms, the student must use it in the x terms to find b, then subtract.', review: teacher('(x + 2)(x² − 3x + 12) = x³ − x² + 6x + 24.') },
  },
  {
    id: 'm-equiv-n24',
    meta: { concepts: ['the square of a sum', 'rearranging an identity'], twist: 'After expanding (a + b)², the student must subtract 2ab, not ab.', review: teacher('a = 5 and b = 2: 25 + 4 = 29.') },
  },
  {
    id: 'm-equiv-n25',
    meta: { concepts: ['factoring a quadratic with leading coefficient 3', 'matching coefficients'], twist: 'After finding p and q from pq = −6 and 3q + p = −7, the student must add them.', review: teacher('(3x + 2)(x − 3) = 3x² − 7x − 6, so p + q = −1.') },
  },
  {
    id: 'm-equiv-n27',
    meta: { concepts: ['factoring a quadratic', 'ordering constants'], twist: 'After finding 3 and 7, the student must use a < b to order them and subtract.', review: teacher('(x + 3)(x + 7) = x² + 10x + 21, so b − a = 4.') },
  },
  {
    id: 'm-equiv-n30',
    why: [
      r`$-1$ uses $5 - 2k$ instead of $2k - 5$, a sign slip when combining the $x$ terms.`,
      r`Correct. $(2x - 5)(x + 3) = 2x^2 + x - 15$.`,
      r`3 is the value of $k$, found from the constant terms; the question asks for $p$.`,
      r`11 adds the products instead of combining $2kx$ and $-5x$: $2(3) + 5$.`,
    ],
    meta: { concepts: ['expanding a product with a constant', 'matching coefficients', 'solving for constants'], twist: 'After finding k = 3 from the constants, the student must use it in the x coefficient, 2k − 5.', mistakes: ['Uses 5 − 2k instead of 2k − 5, a sign slip.', null, 'Answers k = 3 instead of p.', 'Adds 2k and 5 instead of combining 2kx and −5x.'], review: teacher('(2x − 5)(x + 3) = 2x² + x − 15.') },
  },
  {
    id: 'm-equiv-n31',
    meta: { concepts: ['subtracting rational expressions', 'the difference of squares', 'distributing a minus sign'], twist: 'After rewriting over x² − 9, the student must distribute the minus sign to −3.', review: teacher('(x + 3) − (x − 3) = 6.') },
  },
  {
    id: 'm-equiv-n33',
    meta: { concepts: ['the difference of cubes', 'polynomial division', 'reading coefficients'], twist: 'After dividing, the student must add the three coefficients (or evaluate at x = 1).', review: teacher('(2x − 1)(4x² + 2x + 1) = 8x³ − 1, and 4 + 2 + 1 = 7.') },
  },
  {
    id: 'm-equiv-n38',
    meta: { concepts: ['expanding a product with constants', 'solving a sum-and-product system', 'matching coefficients'], twist: 'After finding a and b from ab = 6 and a + b = 5, the student must use a < b before computing c.', review: teacher('(2x + 3)(3x + 5) = 6x² + 19x + 15.') },
  },
  {
    id: 'm-equiv-n41',
    meta: { concepts: ['rewriting powers with a common base', 'solving a system of linear equations'], twist: 'After equating exponents, the student must solve a system and add a and b.', review: teacher('a = b = 2: 9² · 27² = 3¹⁰ and 2(2) − 2 = 2.') },
  },
  {
    id: 'm-equiv-n42',
    meta: { concepts: ['factors of a quadratic', 'matching coefficients', 'solving for a constant'], twist: 'After finding the other factor, 2x + 5, the student must multiply out to read k.', review: teacher('(3x − 4)(2x + 5) = 6x² + 7x − 20.') },
  },
  {
    id: 'm-equiv-n43',
    meta: { concepts: ['completing the square with a leading coefficient', 'vertex form', 'matching constants'], twist: 'After completing the square inside the factor 2, the student must multiply the 9 by 2 before adding 23.', review: teacher('2(x − 3)² + 5 = 2x² − 12x + 23, and 2 + 3 + 5 = 10.') },
  },

  // ---- hard tiers: rebuilt around a constant ----
  {
    id: 'm-equiv-03',
    stem: r`For all $x > 0$, the expression $\sqrt[3]{x^k} \cdot \sqrt{x}$, where $k$ is a constant, is equivalent to $x^{\frac{13}{6}}$. Which of the following is equivalent to $x^k$?`,
    choices: [r`$x^{\frac{5}{3}}$`, r`$x^{5}$`, r`$x^{\frac{13}{2}}$`, r`$x^{13}$`], answer: 1,
    steps: [
      r`**Rewrite the radicals as powers.** $\sqrt[3]{x^k} = x^{\frac{k}{3}}$ (power over root) and $\sqrt{x} = x^{\frac{1}{2}}$.`,
      r`**Multiply by adding exponents.** $x^{\frac{k}{3}} \cdot x^{\frac{1}{2}} = x^{\frac{k}{3} + \frac{1}{2}}$, so $\frac{k}{3} + \frac{1}{2} = \frac{13}{6}$.`,
      r`**Solve for $k$.** $\frac{k}{3} = \frac{13}{6} - \frac{3}{6} = \frac{10}{6} = \frac{5}{3}$, so $k = 5$.`,
      r`**Answer.** $x^k = x^5$: choice B.`,
    ],
    why: [
      r`$x^{\frac{5}{3}}$ is $\sqrt[3]{x^k}$, the cube root of $x^5$; the question asks for $x^k$ itself, which is $x^5$.`,
      r`Correct. $\frac{k}{3} + \frac{1}{2} = \frac{13}{6}$ gives $k = 5$, so $x^k = x^5$.`,
      r`$x^{\frac{13}{2}}$ multiplies $\frac{13}{6}$ by 3 without first subtracting the $\frac{1}{2}$ that comes from $\sqrt{x}$.`,
      r`$x^{13}$ multiplies the exponents, $\frac{k}{3} \cdot \frac{1}{2} = \frac{13}{6}$; multiplying powers adds exponents.`,
    ],
    concept: 'A root is a fractional power: the root index goes in the denominator. Multiplying powers of the same base adds the exponents.',
    strategy: 'Write every factor as a power of x, add the exponents, set the sum equal to 13/6, and solve for k.',
    trap: 'Multiplying the exponents, or answering with the exponent of the cube root instead of k.',
    remember: 'Power over root: ∛(x^k) = x^(k/3).',
    meta: { concepts: ['rational exponents', 'the product of powers', 'solving a linear equation for a constant'], twist: 'After solving k/3 + 1/2 = 13/6, the student must report x^k, not the cube root x^(k/3).', mistakes: ['Stops at the cube root, x^(k/3), instead of x^k.', null, 'Multiplies 13/6 by 3 without first subtracting the 1/2 from the square root.', 'Multiplies the exponents instead of adding them, so (k/3)(1/2) = 13/6.'], review: teacher('k/3 + 1/2 = 13/6 gives k = 5; ∛(x⁵)√x = x^(13/6) at several x.') },
    check: () => {
      const k = 3 * (13 / 6 - 1 / 2);
      return near(k, 5) && eqv((x) => Math.cbrt(x ** k) * Math.sqrt(x), (x) => x ** (13 / 6)) && near(3 * (13 / 6), 13 / 2) && near(6 * (13 / 6), 13);
    },
  },
  {
    id: 'm-equiv-04',
    stem: r`For $x \neq \pm 3$, the equation $\dfrac{2}{x - 3} - \dfrac{x + k}{x^2 - 9} = \dfrac{x + 1}{x^2 - 9}$ is true, where $k$ is a constant. What is the value of $k$?`,
    choices: [r`$-7$`, r`$-5$`, r`$2$`, r`$5$`], answer: 3,
    steps: [
      r`**Use a common denominator.** $x^2 - 9 = (x - 3)(x + 3)$, so $\dfrac{2}{x - 3} = \dfrac{2(x + 3)}{x^2 - 9} = \dfrac{2x + 6}{x^2 - 9}$.`,
      r`**Subtract the whole numerator.** $\dfrac{(2x + 6) - (x + k)}{x^2 - 9} = \dfrac{x + 6 - k}{x^2 - 9}$.`,
      r`**Match the numerators.** $x + 6 - k = x + 1$ for all $x$, so $6 - k = 1$ and $k = 5$.`,
      r`**Check at $x = 0$.** $\dfrac{2}{-3} - \dfrac{5}{-9} = -\dfrac{6}{9} + \dfrac{5}{9} = -\dfrac{1}{9}$, and $\dfrac{1}{-9} = -\dfrac{1}{9}$. ✓ Choice D.`,
    ],
    why: [
      r`$-7$ scales the first numerator by $x - 3$ instead of $x + 3$, writing $2(x - 3) = 2x - 6$, which leads to $-6 - k = 1$.`,
      r`$-5$ forgets to distribute the minus sign to $k$, writing $2x + 6 - x + k$, which leads to $6 + k = 1$.`,
      r`2 multiplies only the $x$ by 2, writing $2(x + 3)$ as $2x + 3$, which leads to $3 - k = 1$.`,
      r`Correct. $(2x + 6) - (x + 5) = x + 1$.`,
    ],
    concept: 'To subtract rational expressions, rewrite them over a common denominator, then subtract the whole second numerator.',
    strategy: 'Factor x² − 9, rewrite 2/(x − 3) over it, subtract the numerators, and match them with x + 1.',
    trap: 'Subtracting x but not k, or scaling the first numerator by the wrong factor.',
    remember: 'Put the subtracted numerator in parentheses: −(x + k) = −x − k.',
    meta: { concepts: ['common denominators of rational expressions', 'distributing a minus sign', 'matching coefficients'], twist: 'After combining the fractions, the student must match the numerators to solve for k.', mistakes: ['Scales the first numerator by x − 3 instead of x + 3.', 'Forgets to distribute the minus sign to k.', 'Multiplies only the x by 2, writing 2x + 3 instead of 2x + 6.', null], review: teacher('k = 5 makes both sides agree at several x; the slips give −7, −5 and 2.') },
    check: () => {
      const k = 6 - 1;
      return k === 5 && eqv((x) => 2 / (x - 3) - (x + k) / (x * x - 9), (x) => (x + 1) / (x * x - 9), [0, 1.5, 4, 5.5, 8])
        && -6 - -7 === 1 && 6 + -5 === 1 && 3 - 2 === 1;
    },
  },
  {
    id: 'm-equiv-07',
    stem: r`The expression $16x^4 - 81y^4$ can be written as $(ax^2 + by^2)(cx + dy)(cx - dy)$, where $a$, $b$, $c$ and $d$ are positive constants. What is the value of $a + b + c + d$?`,
    choices: [r`$13$`, r`$18$`, r`$26$`, r`$110$`], answer: 1,
    steps: [
      r`**First difference of squares.** $16x^4 - 81y^4 = (4x^2)^2 - (9y^2)^2 = (4x^2 + 9y^2)(4x^2 - 9y^2)$.`,
      r`**Second difference of squares.** $4x^2 - 9y^2 = (2x)^2 - (3y)^2 = (2x + 3y)(2x - 3y)$. The sum of squares $4x^2 + 9y^2$ does not factor further.`,
      r`**Read the constants.** $a = 4$, $b = 9$, $c = 2$ and $d = 3$.`,
      r`**Add.** $4 + 9 + 2 + 3 = 18$: choice B.`,
    ],
    why: [
      r`13 adds only $a = 4$ and $b = 9$ from the first factor and leaves out $c$ and $d$.`,
      r`Correct. $16x^4 - 81y^4 = (4x^2 + 9y^2)(2x + 3y)(2x - 3y)$, and $4 + 9 + 2 + 3 = 18$.`,
      r`26 factors $4x^2 - 9y^2$ as $(4x + 9y)(4x - 9y)$, forgetting to take square roots in the second step.`,
      r`110 forgets to take square roots in both steps, using $a = 16$, $b = 81$, $c = 4$ and $d = 9$.`,
    ],
    concept: 'A difference of fourth powers is a difference of squares twice: once for the squares of x² and y², then again for the difference factor.',
    strategy: 'Factor as (4x² + 9y²)(4x² − 9y²), factor the second piece again, then read a, b, c and d.',
    trap: 'Forgetting to take the square roots, or factoring the sum of squares.',
    remember: 'A² − B² = (A + B)(A − B); a sum of squares does not factor over the real numbers.',
    meta: { concepts: ['the difference of squares, applied twice', 'factoring with two variables', 'reading constants from a factored form'], twist: 'After the first factoring, the student must factor the difference again and then add all four constants.', mistakes: ['Adds only a and b, forgetting c and d.', null, 'Forgets to take square roots in the second step, using c = 4 and d = 9.', 'Forgets to take square roots in both steps, using 16, 81, 4 and 9.'], review: teacher('(4x² + 9y²)(2x + 3y)(2x − 3y) matches 16x⁴ − 81y⁴ at several points, and 4 + 9 + 2 + 3 = 18.') },
    check: () => {
      const [a, b, c, d] = [4, 9, 2, 3];
      const pts = [[1, 2], [3, -1], [0.5, 1.5], [2.2, 0.7]];
      return pts.every(([x, y]) => near(16 * x ** 4 - 81 * y ** 4, (a * x * x + b * y * y) * (c * x + d * y) * (c * x - d * y))) && a + b + c + d === 18 && a + b === 13 && a + b + 4 + 9 === 26 && 16 + 81 + 4 + 9 === 110;
    },
  },
  {
    id: 'm-equiv-08',
    stem: r`For $x > 0$, the expression $\sqrt{50x^3} - x\sqrt{kx}$, where $k$ is a positive constant, is equivalent to $3x\sqrt{2x}$. What is the value of $k$?`,
    choices: [r`$4$`, r`$8$`, r`$18$`, r`$32$`], answer: 1,
    steps: [
      r`**Simplify the first radical.** $\sqrt{50x^3} = \sqrt{25x^2 \cdot 2x} = 5x\sqrt{2x}$.`,
      r`**Find the second term.** $5x\sqrt{2x} - x\sqrt{kx} = 3x\sqrt{2x}$, so $x\sqrt{kx} = 2x\sqrt{2x}$.`,
      r`**Solve.** $\sqrt{kx} = 2\sqrt{2x} = \sqrt{4 \cdot 2x} = \sqrt{8x}$, so $k = 8$.`,
      r`**Check at $x = 2$.** $\sqrt{400} - 2\sqrt{16} = 20 - 8 = 12$, and $3(2)\sqrt{4} = 12$. ✓ Choice B.`,
    ],
    why: [
      r`4 sets $\sqrt{k} = 2$, dropping the $\sqrt{2}$ that stays with $2\sqrt{2x}$; the needed term is $2x\sqrt{2x} = x\sqrt{8x}$.`,
      r`Correct. $5x\sqrt{2x} - x\sqrt{8x} = 5x\sqrt{2x} - 2x\sqrt{2x} = 3x\sqrt{2x}$.`,
      r`18 rewrites $3x\sqrt{2x}$ as $\sqrt{18x^3}$ and uses 18 as $k$, but $k$ is inside the second term, not the answer.`,
      r`32 subtracts the radicands, $50 - k = 18$; radicals combine only when their radicands match, so subtract coefficients instead.`,
    ],
    concept: 'Simplify radicals by pulling out perfect-square factors. Only like radicals combine, by adding or subtracting their coefficients.',
    strategy: 'Simplify √(50x³) to 5x√(2x). The second term must be 2x√(2x); move the 2 back under the root to find k.',
    trap: 'Subtracting the numbers under the radicals, or dropping the √2 when matching.',
    remember: '2√(2x) = √(4 · 2x) = √(8x).',
    meta: { concepts: ['simplifying radicals', 'combining like radicals', 'solving for a constant under a radical'], twist: 'After finding that the second term must be 2x√(2x), the student must move the 2 back under the root to get k.', mistakes: ['Sets √k = 2, dropping the √2 that stays with 2√(2x).', null, 'Rewrites 3x√(2x) as √(18x³) and uses 18 as k.', 'Subtracts the radicands, 50 − k = 18, instead of the coefficients.'], review: teacher('k = 8 makes √(50x³) − x√(8x) = 3x√(2x) at several x.') },
    check: () => {
      const k = (2 * Math.sqrt(2)) ** 2;
      return near(k, 8) && eqv((x) => Math.sqrt(50 * x ** 3) - x * Math.sqrt(k * x), (x) => 3 * x * Math.sqrt(2 * x)) && !eqv((x) => Math.sqrt(50 * x ** 3) - x * Math.sqrt(4 * x), (x) => 3 * x * Math.sqrt(2 * x)) && 50 - 32 === 18;
    },
  },
  {
    id: 'm-equiv-10',
    stem: r`For $x > 0$, the expression $\dfrac{1}{\dfrac{1}{x + 2} + \dfrac{1}{x + k}}$, where $k$ is a positive constant, is equivalent to $\dfrac{x^2 + 6x + 8}{2x + 6}$. What is the value of $k$?`,
    choices: [r`$3$`, r`$4$`, r`$6$`, r`$8$`], answer: 1,
    steps: [
      r`**Add the fractions in the denominator.** $\dfrac{1}{x + 2} + \dfrac{1}{x + k} = \dfrac{(x + k) + (x + 2)}{(x + 2)(x + k)} = \dfrac{2x + 2 + k}{(x + 2)(x + k)}$.`,
      r`**Take the reciprocal.** The expression is $\dfrac{(x + 2)(x + k)}{2x + 2 + k} = \dfrac{x^2 + (2 + k)x + 2k}{2x + 2 + k}$.`,
      r`**Match.** The numerator gives $2 + k = 6$ and $2k = 8$, so $k = 4$; the denominator agrees: $2x + 2 + 4 = 2x + 6$. ✓`,
      r`**Answer.** $k = 4$: choice B.`,
    ],
    why: [
      r`3 matches $2x + 6$ with $2(x + k)$, but the denominator is $(x + k) + (x + 2) = 2x + 2 + k$, not $2x + 2k$.`,
      r`Correct. With $k = 4$, the expression is $\dfrac{(x + 2)(x + 4)}{2x + 6} = \dfrac{x^2 + 6x + 8}{2x + 6}$.`,
      r`6 matches the coefficient 6 with $k$, but the $x$ coefficient of $(x + 2)(x + k)$ is $2 + k$.`,
      r`8 matches the constant 8 with $k$, but the constant of $(x + 2)(x + k)$ is $2k$.`,
    ],
    concept: 'One divided by a fraction is the fraction flipped. Add the small fractions first, then take the reciprocal of the sum.',
    strategy: 'Write the denominator as one fraction, flip it, then match the numerator x² + (2 + k)x + 2k with x² + 6x + 8.',
    trap: 'Matching a single number with k instead of with the expression in k that it came from.',
    remember: 'The reciprocal of a sum is not the sum of the reciprocals.',
    meta: { concepts: ['adding rational expressions', 'reciprocals of fractions', 'matching coefficients'], twist: 'After simplifying the complex fraction, the student must match coefficients and confirm the denominator agrees.', mistakes: ['Matches 2x + 6 with 2(x + k) instead of 2x + 2 + k.', null, 'Matches the coefficient 6 with k instead of with 2 + k.', 'Matches the constant 8 with k instead of with 2k.'], review: teacher('k = 4 makes the expressions agree at several x > 0; k = 3, 6 and 8 do not.') },
    check: () => {
      const k = 6 - 2; const f = (kk: number) => (x: number) => 1 / (1 / (x + 2) + 1 / (x + kk)); const g = (x: number) => (x * x + 6 * x + 8) / (2 * x + 6);
      return k === 4 && 2 * k === 8 && eqv(f(k), g, [0.5, 1, 2.5, 7]) && ![3, 6, 8].some((kk) => eqv(f(kk), g, [0.5, 1, 2.5, 7]));
    },
  },
  {
    id: 'm-equiv-12',
    stem: r`The expression $(x^2 - 6x)^2 - 2(x^2 - 6x) - k$, where $k$ is a constant, has $x - 7$ as a factor. Which of the following is also a factor of the expression?`,
    choices: [r`$x + 5$`, r`$x - 5$`, r`$x + 7$`, r`$x - 3$`], answer: 1,
    steps: [
      r`**Find $k$.** A factor $x - 7$ means the expression is 0 at $x = 7$. There $x^2 - 6x = 49 - 42 = 7$, so $49 - 14 - k = 0$ and $k = 35$.`,
      r`**Substitute $u = x^2 - 6x$.** The expression is $u^2 - 2u - 35 = (u - 7)(u + 5)$.`,
      r`**Substitute back and factor.** $(x^2 - 6x - 7)(x^2 - 6x + 5) = (x - 7)(x + 1)(x - 1)(x - 5)$.`,
      r`**Answer.** Of the choices, only $x - 5$ is a factor: choice B. Check at $x = 5$: $u = -5$ and $25 + 10 - 35 = 0$. ✓`,
    ],
    why: [
      r`$x + 5$ comes from the factor $u + 5$, but $u$ stands for $x^2 - 6x$; at $x = -5$, $u = 55$ and the expression is 2,880, not 0.`,
      r`Correct. $x^2 - 6x + 5 = (x - 1)(x - 5)$, and at $x = 5$ the expression is $25 + 10 - 35 = 0$.`,
      r`$x + 7$ flips the sign of the given factor; at $x = -7$, $u = 91$ and the expression is far from 0.`,
      r`$x - 3$ uses the 3 from the vertex of $x^2 - 6x$; at $x = 3$, $u = -9$ and the expression is $81 + 18 - 35 = 64$, not 0.`,
    ],
    concept: 'A factor x − r means the expression is 0 at x = r. A repeated chunk can be replaced by one letter to factor.',
    strategy: 'Use x = 7 to find k. Then let u = x² − 6x, factor in u, substitute back, and factor each quadratic.',
    trap: 'Reading u + 5 as x + 5.',
    remember: 'After factoring in u, put x² − 6x back before reading the factors.',
    meta: { concepts: ['the factor theorem', 'substitution to factor a quartic', 'factoring quadratics'], twist: 'After finding k = 35 from the given factor, the student must factor completely in terms of x, not u.', mistakes: ['Treats the factor u + 5 as x + 5, forgetting that u stands for x² − 6x.', null, 'Flips the sign of the given factor, x − 7, to x + 7.', 'Uses the 3 from the vertex of x² − 6x instead of solving for the zeros.'], review: teacher('k = 35; the expression is 0 at x = 7, −1, 1 and 5, and not at −5, −7 or 3.') },
    check: () => {
      const k = 7 * 7 - 2 * 7; const p = (x: number) => (x * x - 6 * x) ** 2 - 2 * (x * x - 6 * x) - k;
      return k === 35 && [7, -1, 1, 5].every((z) => p(z) === 0) && p(-5) === 2880 && p(-7) !== 0 && p(3) === 64;
    },
  },
  {
    id: 'm-equiv-14',
    stem: r`For $x > 3$, the expression $\dfrac{x^2 - 9}{x^2 - x - 6} \div \dfrac{x + 3}{x^2 - k}$, where $k$ is a constant, is equivalent to $x - 2$. What is the value of $k$?`,
    choices: [r`$-4$`, r`$2$`, r`$4$`, r`$9$`], answer: 2,
    steps: [
      r`**Simplify the first fraction.** $\dfrac{x^2 - 9}{x^2 - x - 6} = \dfrac{(x - 3)(x + 3)}{(x - 3)(x + 2)} = \dfrac{x + 3}{x + 2}$.`,
      r`**Divide by multiplying by the reciprocal.** $\dfrac{x + 3}{x + 2} \cdot \dfrac{x^2 - k}{x + 3} = \dfrac{x^2 - k}{x + 2}$.`,
      r`**Match.** $\dfrac{x^2 - k}{x + 2} = x - 2$ means $x^2 - k = (x - 2)(x + 2) = x^2 - 4$, so $k = 4$.`,
      r`**Check at $x = 4$.** $\dfrac{7}{6} \div \dfrac{7}{12} = 2$, and $4 - 2 = 2$. ✓ Choice C.`,
    ],
    why: [
      r`$-4$ writes $(x - 2)(x + 2)$ as $x^2 + 4$, a sign error; the product of a sum and a difference is $x^2 - 4$.`,
      r`2 treats $x^2 - k$ as if it were $x - k$ and matches it with $x - 2$; the quotient is $\frac{x^2 - k}{x + 2}$.`,
      r`Correct. With $k = 4$, $\dfrac{x^2 - 4}{x + 2} = x - 2$.`,
      r`9 matches $x^2 - k$ with the numerator $x^2 - 9$ of the first fraction, but those two expressions play different roles.`,
    ],
    concept: 'Dividing by a fraction means multiplying by its reciprocal. Factor everything, cancel common factors, then match.',
    strategy: 'Simplify the first fraction, flip the second, cancel x + 3, and set (x² − k)/(x + 2) equal to x − 2.',
    trap: 'A sign error in (x − 2)(x + 2), or matching numbers that play different roles.',
    remember: '(x − 2)(x + 2) = x² − 4.',
    meta: { concepts: ['factoring quadratics', 'dividing rational expressions', 'matching to find a constant'], twist: 'After simplifying the quotient to (x² − k)/(x + 2), the student must multiply x − 2 by x + 2 to find k.', mistakes: ['Writes (x − 2)(x + 2) as x² + 4, a sign error.', 'Treats x² − k as x − k and matches it with x − 2.', null, 'Matches x² − k with the first numerator, x² − 9.'], review: teacher('k = 4 makes the quotient equal x − 2 at several x > 3; k = −4, 2 and 9 do not.') },
    check: () => {
      const f = (k: number) => (x: number) => (x * x - 9) / (x * x - x - 6) / ((x + 3) / (x * x - k));
      return eqv(f(4), (x) => x - 2, [4, 5.5, 7, 10]) && ![-4, 2, 9].some((k) => eqv(f(k), (x) => x - 2, [4, 5.5, 7, 10]));
    },
  },
  {
    id: 'm-x-equiv-01',
    stem: r`For a positive number $x$, $x + \dfrac{1}{x} = k$ and $x^2 + \dfrac{1}{x^2} = 7$, where $k$ is a positive constant. What is the value of $x^3 + \dfrac{1}{x^3}$?`,
    answer: ['18'],
    steps: [
      r`**Find $k$.** Squaring, $\left(x + \dfrac{1}{x}\right)^2 = x^2 + 2 + \dfrac{1}{x^2}$, so $k^2 = 7 + 2 = 9$ and, since $k > 0$, $k = 3$.`,
      r`**Cube the sum.** $\left(x + \dfrac{1}{x}\right)^3 = x^3 + 3x + \dfrac{3}{x} + \dfrac{1}{x^3} = x^3 + \dfrac{1}{x^3} + 3\left(x + \dfrac{1}{x}\right)$.`,
      r`**Substitute.** $27 = x^3 + \dfrac{1}{x^3} + 3(3)$.`,
      r`**Answer.** $x^3 + \dfrac{1}{x^3} = 27 - 9 = 18$.`,
    ],
    why: [
      r`27: this cubes $k = 3$ and forgets the middle terms of the expansion, which contribute $3\left(x + \frac{1}{x}\right) = 9$.`,
      r`21: this multiplies $k = 3$ by the given 7, as if $x^3 + \frac{1}{x^3}$ were the product of the two sums; that product also includes $x + \frac{1}{x}$.`,
      r`About 10.6: this treats $k^2$ as 7, forgetting the cross term 2 that squaring adds; then $k = \sqrt{7}$ and $k^3 - 3k = 4\sqrt{7} \approx 10.6$.`,
    ],
    concept: 'Powers of x + 1/x expand into sums of x^n + 1/x^n plus cross terms; each identity lets you climb from one power to the next.',
    strategy: 'Square x + 1/x to find k from the given 7, then cube it and subtract 3k.',
    trap: 'Forgetting the cross term 2 when squaring, or the middle terms when cubing.',
    remember: 'x³ + 1/x³ = k³ − 3k when x + 1/x = k.',
    meta: { concepts: ['squaring a binomial', 'cubing a binomial', 'solving for a constant from an identity'], twist: 'After finding k = 3 from the squares, the student must cube the sum and remove the middle terms.', review: teacher('the root x of x + 1/x = 3 gives x² + 1/x² = 7 and x³ + 1/x³ = 18; 3 · 7 = 21 = 18 + 3.') },
    check: () => {
      const k = Math.sqrt(7 + 2); const x = roots((t) => t + 1 / t - k, 1.01, 10)[0];
      return near(k, 3) && near(x * x + 1 / (x * x), 7, 1e-6) && near(x ** 3 + 1 / x ** 3, 18, 1e-6) && near(k * 7, x ** 3 + 1 / x ** 3 + (x + 1 / x), 1e-6) && near(Math.sqrt(7) ** 3 - 3 * Math.sqrt(7), 4 * Math.sqrt(7)) && near(4 * Math.sqrt(7), 10.58, 1e-3);
    },
  },
  {
    id: 'm-c-equiv-02',
    stem: r`For $x > 0$, the expression $\dfrac{\sqrt[3]{x^5} \cdot \sqrt{x}}{x^k}$, where $k$ is a constant, is equivalent to $\sqrt[6]{x}$. What is the value of $k$?`,
    choices: [r`$-2$`, r`$\frac{2}{3}$`, r`$2$`, r`$\frac{13}{6}$`], answer: 2,
    steps: [
      r`**Rewrite the roots as powers.** $\sqrt[3]{x^5} = x^{\frac{5}{3}}$, $\sqrt{x} = x^{\frac{1}{2}}$ and $\sqrt[6]{x} = x^{\frac{1}{6}}$.`,
      r`**Combine the exponents.** Multiplying adds and dividing subtracts: $\frac{5}{3} + \frac{1}{2} - k = \frac{13}{6} - k$.`,
      r`**Match.** $\frac{13}{6} - k = \frac{1}{6}$, so $k = \frac{12}{6} = 2$.`,
      r`**Answer.** Choice C. Check at $x = 64$: $\sqrt[3]{64^5} = 1024$ and $\sqrt{64} = 8$, so $\dfrac{8192}{64^2} = 2 = \sqrt[6]{64}$. ✓`,
    ],
    why: [
      r`$-2$ adds $k$ instead of subtracting it, $\frac{13}{6} + k = \frac{1}{6}$; dividing by $x^k$ subtracts the exponent.`,
      r`$\frac{2}{3}$ multiplies the exponents $\frac{5}{3} \cdot \frac{1}{2} = \frac{5}{6}$ instead of adding them, then solves $\frac{5}{6} - k = \frac{1}{6}$.`,
      r`Correct. $\frac{5}{3} + \frac{1}{2} - 2 = \frac{10 + 3 - 12}{6} = \frac{1}{6}$.`,
      r`$\frac{13}{6}$ is the exponent of the numerator, $\frac{5}{3} + \frac{1}{2}$; the question asks for $k$, which must still be solved for.`,
    ],
    concept: 'Write every root as a fractional power. Multiplying powers adds exponents; dividing subtracts them.',
    strategy: 'Add the exponents in the numerator, subtract k, and set the result equal to 1/6.',
    trap: 'Multiplying the exponents, or adding k instead of subtracting it.',
    remember: 'x^m / x^k = x^(m − k).',
    meta: { concepts: ['rational exponents', 'the product and quotient of powers', 'solving a linear equation for a constant'], twist: 'After combining the numerator to x^(13/6), the student must solve 13/6 − k = 1/6.', mistakes: ['Adds k instead of subtracting it when dividing by x^k.', 'Multiplies the exponents 5/3 and 1/2 instead of adding them.', null, 'Answers the exponent of the numerator, 13/6, instead of solving for k.'], review: teacher('k = 2 makes the expression equal x^(1/6) at several x > 0.') },
    check: () => {
      const k = 5 / 3 + 1 / 2 - 1 / 6;
      return near(k, 2) && eqv((x) => (Math.cbrt(x ** 5) * Math.sqrt(x)) / x ** k, (x) => x ** (1 / 6)) && near(13 / 6 + -2, 1 / 6) && near(5 / 6 - 2 / 3, 1 / 6) && near(Math.cbrt(64 ** 5) * 8 / 64 ** 2, 2);
    },
  },
  {
    id: 'm-equiv-n2',
    stem: r`For $x > 0$, the expression $\left(x^{\frac{2}{3}}\right)^k \cdot x^{\frac{1}{2}}$, where $k$ is a constant, is equivalent to $x$. What is the value of $k$?`,
    choices: [r`$-\frac{1}{6}$`, r`$\frac{3}{4}$`, r`$\frac{3}{2}$`, r`$3$`], answer: 1,
    steps: [
      r`**Power of a power: multiply exponents.** $\left(x^{\frac{2}{3}}\right)^k = x^{\frac{2k}{3}}$.`,
      r`**Product of powers: add exponents.** $x^{\frac{2k}{3}} \cdot x^{\frac{1}{2}} = x^{\frac{2k}{3} + \frac{1}{2}}$, and $x = x^1$.`,
      r`**Solve.** $\frac{2k}{3} + \frac{1}{2} = 1$, so $\frac{2k}{3} = \frac{1}{2}$ and $k = \frac{3}{4}$.`,
      r`**Check.** $\frac{2}{3} \cdot \frac{3}{4} = \frac{1}{2}$, and $\frac{1}{2} + \frac{1}{2} = 1$. ✓ Choice B.`,
    ],
    why: [
      r`$-\frac{1}{6}$ adds all three exponents, $\frac{2}{3} + k + \frac{1}{2} = 1$; a power of a power multiplies the exponents.`,
      r`Correct. $\left(x^{\frac{2}{3}}\right)^{\frac{3}{4}} = x^{\frac{1}{2}}$, and $x^{\frac{1}{2}} \cdot x^{\frac{1}{2}} = x$.`,
      r`$\frac{3}{2}$ drops the factor $x^{\frac{1}{2}}$ and solves $\frac{2k}{3} = 1$; the second factor also contributes to the exponent.`,
      r`3 multiplies all three exponents, $\frac{2}{3} \cdot k \cdot \frac{1}{2} = 1$; the last step is a product of powers, so those exponents add.`,
    ],
    concept: 'A power of a power multiplies exponents; a product of powers with the same base adds them.',
    strategy: 'Write the exponent of the whole expression in terms of k, set it equal to 1, and solve.',
    trap: 'Adding where you should multiply, or multiplying where you should add.',
    remember: '(x^a)^b = x^(ab); x^a · x^b = x^(a + b).',
    meta: { concepts: ['power of a power', 'the product of powers', 'solving a linear equation for a constant'], twist: 'After writing the total exponent as 2k/3 + 1/2, the student must set it equal to 1 and solve for k.', mistakes: ['Adds all three exponents, treating the outer power as a product.', null, 'Drops the second factor, x^(1/2), and solves 2k/3 = 1.', 'Multiplies all three exponents instead of adding the last one.'], review: teacher('k = 3/4 makes (x^(2/3))^k · x^(1/2) = x at several x > 0.') },
    check: () => {
      const k = (1 - 1 / 2) * (3 / 2);
      return near(k, 0.75) && eqv((x) => (x ** (2 / 3)) ** k * x ** 0.5, (x) => x) && near(2 / 3 + -1 / 6 + 1 / 2, 1) && near((2 / 3) * 1.5, 1) && near((2 / 3) * 3 * 0.5, 1);
    },
  },
  {
    id: 'm-equiv-n7',
    stem: r`For $x > 1$, the expression $\dfrac{x}{x - 1} - \dfrac{k}{x^2 - x}$, where $k$ is a constant, is equivalent to $\dfrac{x + 1}{x}$. What is the value of $k$?`,
    choices: [r`$-1$`, r`$0$`, r`$1$`, r`$2$`], answer: 2,
    steps: [
      r`**Factor the second denominator.** $x^2 - x = x(x - 1)$, which is the common denominator.`,
      r`**Rewrite and subtract.** $\dfrac{x}{x - 1} = \dfrac{x^2}{x(x - 1)}$, so the expression is $\dfrac{x^2 - k}{x(x - 1)}$.`,
      r`**Match.** $\dfrac{x + 1}{x} = \dfrac{(x + 1)(x - 1)}{x(x - 1)} = \dfrac{x^2 - 1}{x(x - 1)}$, so $x^2 - k = x^2 - 1$ and $k = 1$.`,
      r`**Check at $x = 2$.** $2 - \dfrac{1}{2} = \dfrac{3}{2}$, and $\dfrac{3}{2}$. ✓ Choice C.`,
    ],
    why: [
      r`$-1$ compares the numerators directly, $x - k = x + 1$, without first rewriting the fractions over a common denominator.`,
      r`0 drops the $-1$ when expanding $(x + 1)(x - 1)$, writing $x^2$ instead of $x^2 - 1$.`,
      r`Correct. With $k = 1$, $\dfrac{x^2 - 1}{x(x - 1)} = \dfrac{(x + 1)(x - 1)}{x(x - 1)} = \dfrac{x + 1}{x}$.`,
      r`2 misreads the denominator $x^2 - x$ as $x^2$, so testing $x = 2$ gives $2 - \frac{k}{4} = \frac{3}{2}$.`,
    ],
    concept: 'To subtract rational expressions, factor the denominators and rewrite over the least common denominator.',
    strategy: 'Combine the left side into (x² − k)/(x(x − 1)), rewrite (x + 1)/x over the same denominator, and match numerators.',
    trap: 'Comparing numerators of fractions whose denominators differ.',
    remember: 'Numerators can be matched only after the denominators are the same.',
    meta: { concepts: ['factoring a denominator', 'subtracting rational expressions', 'the difference of squares'], twist: 'After combining the fractions, the student must rewrite (x + 1)/x over x(x − 1) before matching numerators.', mistakes: ['Matches the numerators directly without a common denominator.', 'Drops the −1 when expanding (x + 1)(x − 1).', null, 'Misreads the denominator x² − x as x², which gives k = 2 when x = 2 is tested.'], review: teacher('k = 1 makes the expression equal (x + 1)/x at several x > 1; k = −1, 0 and 2 do not.') },
    check: () => {
      const f = (k: number) => (x: number) => x / (x - 1) - k / (x * x - x); const g = (x: number) => (x + 1) / x;
      return eqv(f(1), g) && ![-1, 0, 2].some((k) => eqv(f(k), g)) && near(2 - 2 / 4, 3 / 2);
    },
  },
  {
    id: 'm-equiv-n9',
    stem: r`For $x \neq -2$ and $x \neq 2$, the expression $\dfrac{x^2 + kx + 6}{x^2 - 4}$, where $k$ is a constant, is equivalent to $\dfrac{x + 3}{x - 2}$. What is the value of $k$?`,
    choices: [r`$-5$`, r`$1$`, r`$5$`, r`$6$`], answer: 2,
    steps: [
      r`**Factor the denominator.** $x^2 - 4 = (x - 2)(x + 2)$.`,
      r`**Rewrite the target over the same denominator.** $\dfrac{x + 3}{x - 2} = \dfrac{(x + 3)(x + 2)}{(x - 2)(x + 2)} = \dfrac{x^2 + 5x + 6}{x^2 - 4}$.`,
      r`**Match the numerators.** $x^2 + kx + 6 = x^2 + 5x + 6$, so $k = 5$.`,
      r`**Check at $x = 0$.** $\dfrac{6}{-4} = -1.5$ and $\dfrac{3}{-2} = -1.5$. ✓ Choice C.`,
    ],
    why: [
      r`$-5$ comes from a sign slip in $(x + 3)(x + 2)$, written as $x^2 - 5x + 6$; both factors are sums, so the middle term is $+5x$.`,
      r`1 multiplies by $x - 2$ instead of $x + 2$, getting $x^2 + x - 6$, and matches only the $x$ term; the constant would then be $-6$, not 6.`,
      r`Correct. $(x + 3)(x + 2) = x^2 + 5x + 6$, and the common factor $x + 2$ cancels.`,
      r`6 reads $k$ from the constant term of the numerator; the constant is already 6, and $k$ is the coefficient of $x$.`,
    ],
    concept: 'A rational expression simplifies by canceling common factors. Reverse it by multiplying top and bottom by the missing factor.',
    strategy: 'Factor x² − 4, multiply (x + 3)/(x − 2) by (x + 2)/(x + 2), and match the numerators.',
    trap: 'Multiplying by the wrong factor, or reading k from the constant term.',
    remember: 'Cancel factors, never terms.',
    meta: { concepts: ['factoring a difference of squares', 'equivalent rational expressions', 'matching coefficients'], twist: 'After rewriting the target over x² − 4, the student must expand (x + 3)(x + 2) and match the x term.', mistakes: ['Makes a sign slip in (x + 3)(x + 2), getting −5x.', 'Multiplies by x − 2 instead of x + 2 and matches only the x term.', null, 'Reads k from the constant term, 6, instead of the x coefficient.'], review: teacher('k = 5 makes the expressions agree at several x; k = −5, 1 and 6 do not.') },
    check: () => {
      const f = (k: number) => (x: number) => (x * x + k * x + 6) / (x * x - 4); const g = (x: number) => (x + 3) / (x - 2);
      return eqv(f(5), g, [0, 1.5, 3, 4.5, 6]) && ![-5, 1, 6].some((k) => eqv(f(k), g, [0, 1.5, 3, 4.5, 6]));
    },
  },
  {
    id: 'm-equiv-n11',
    stem: r`For $x > 0$, the expression $\left(kx^6\right)^{\frac{2}{3}}$, where $k$ is a positive constant, is equivalent to $9x^4$. What is the value of $k$?`,
    choices: [r`$6$`, r`$27$`, r`$81$`, r`$729$`], answer: 1,
    steps: [
      r`**Apply the exponent to each factor.** $\left(kx^6\right)^{\frac{2}{3}} = k^{\frac{2}{3}} \cdot x^{6 \cdot \frac{2}{3}} = k^{\frac{2}{3}}x^4$. The $x^4$ already matches.`,
      r`**Match the coefficients.** $k^{\frac{2}{3}} = 9$.`,
      r`**Undo the $\frac{2}{3}$ power.** Raise both sides to the $\frac{3}{2}$ power: $k = 9^{\frac{3}{2}} = \left(\sqrt{9}\right)^3 = 27$.`,
      r`**Check.** $27^{\frac{2}{3}} = \left(\sqrt[3]{27}\right)^2 = 9$. ✓ Choice B.`,
    ],
    why: [
      r`6 multiplies 9 by $\frac{2}{3}$ instead of raising 9 to the $\frac{3}{2}$ power; exponents undo with powers, not products.`,
      r`Correct. $k^{\frac{2}{3}} = 9$ gives $k = 9^{\frac{3}{2}} = 27$.`,
      r`81 squares 9 instead of raising it to the $\frac{3}{2}$ power; that undoes a square root, not a $\frac{2}{3}$ power.`,
      r`729 cubes 9 instead of raising it to the $\frac{3}{2}$ power; it forgets the square root in $9^{\frac{3}{2}}$.`,
    ],
    concept: 'A power of a product applies to each factor. To undo a power p/q, raise both sides to the reciprocal power q/p.',
    strategy: 'Apply the 2/3 power to k and to x⁶ separately, then solve k^(2/3) = 9 by raising both sides to the 3/2 power.',
    trap: 'Multiplying by the exponent instead of raising to a power.',
    remember: 'k^(2/3) = 9 → k = 9^(3/2) = 27.',
    meta: { concepts: ['power of a product', 'rational exponents', 'solving an equation with a fractional power'], twist: 'After matching k^(2/3) = 9, the student must undo the 2/3 power to find k.', mistakes: ['Multiplies 9 by 2/3 instead of raising it to the 3/2 power.', null, 'Squares 9 instead of raising it to the 3/2 power.', 'Cubes 9, forgetting the square root in 9^(3/2).'], review: teacher('k = 27 makes (kx⁶)^(2/3) = 9x⁴ at several x > 0.') },
    check: () => {
      const k = 9 ** 1.5;
      return near(k, 27) && eqv((x) => (k * x ** 6) ** (2 / 3), (x) => 9 * x ** 4) && 9 * (2 / 3) === 6 && 9 ** 2 === 81 && 9 ** 3 === 729;
    },
  },
  {
    id: 'm-equiv-n16',
    stem: r`For $x > 0$, $\dfrac{1}{\sqrt[3]{x^2}} = x^k$, where $k$ is a constant. Which of the following is equivalent to $x^{-k}$?`,
    choices: [r`$\sqrt[3]{x^2}$`, r`$\sqrt{x^3}$`, r`$-\sqrt[3]{x^2}$`, r`$\dfrac{1}{\sqrt[3]{x^2}}$`], answer: 0,
    steps: [
      r`**Write the root as a power.** $\sqrt[3]{x^2} = x^{\frac{2}{3}}$: the root index 3 goes in the denominator.`,
      r`**A reciprocal is a negative exponent.** $\dfrac{1}{x^{\frac{2}{3}}} = x^{-\frac{2}{3}}$, so $k = -\frac{2}{3}$.`,
      r`**Find $x^{-k}$.** $-k = \frac{2}{3}$, so $x^{-k} = x^{\frac{2}{3}} = \sqrt[3]{x^2}$.`,
      r`**Answer.** Choice A. (Changing the sign of the exponent takes the reciprocal; it never makes the value negative.)`,
    ],
    why: [
      r`Correct. $k = -\frac{2}{3}$, so $x^{-k} = x^{\frac{2}{3}} = \sqrt[3]{x^2}$, the reciprocal of the given expression.`,
      r`$\sqrt{x^3} = x^{\frac{3}{2}}$ swaps the root and the power; in $x^{\frac{2}{3}}$ the 3 is the root and the 2 is the power.`,
      r`A negative exponent gives a reciprocal, not a negative value, so $x^{-k}$ is positive for every $x > 0$.`,
      r`This is $x^k$ itself, the given expression; changing the sign of the exponent takes its reciprocal.`,
    ],
    concept: 'A negative exponent means a reciprocal, and a fractional exponent means a root: x^(−2/3) = 1/∛(x²).',
    strategy: 'Find k = −2/3 from the given expression, then change the sign of the exponent and rewrite as a root.',
    trap: 'Reading a negative exponent as a negative value, or swapping the root and the power.',
    remember: 'x^(−k) = 1/x^k: switching the sign of the exponent flips the expression.',
    meta: { concepts: ['negative exponents', 'rational exponents as roots', 'reciprocals'], twist: 'After finding k = −2/3, the student must change its sign and rewrite x^(2/3) as a root.', mistakes: [null, 'Swaps the root and the power, writing x^(3/2).', 'Treats the negative exponent as a negative value.', 'Forgets to change the sign of the exponent, answering x^k itself.'], review: teacher('k = −2/3; x^(−k) equals ∛(x²) at several x > 0 and differs from the other choices.') },
    check: () => {
      const k = -2 / 3; const t = (x: number) => x ** -k;
      return eqv((x) => 1 / Math.cbrt(x * x), (x) => x ** k) && eqv(t, (x) => Math.cbrt(x * x)) && !eqv(t, (x) => Math.sqrt(x ** 3)) && !eqv(t, (x) => -Math.cbrt(x * x)) && !eqv(t, (x) => 1 / Math.cbrt(x * x));
    },
  },
  {
    id: 'm-equiv-n18',
    stem: r`For $x \neq 2$ and $x \neq -2$, the expression $\dfrac{x^3 - 8}{x^2 - 4} - \dfrac{x^2 + k}{x + 2}$, where $k$ is a constant, is equivalent to $\dfrac{2x}{x + 2}$. What is the value of $k$?`,
    choices: [r`$-4$`, r`$0$`, r`$4$`, r`$8$`], answer: 2,
    steps: [
      r`**Factor the first fraction.** $x^3 - 8 = (x - 2)(x^2 + 2x + 4)$ (difference of cubes) and $x^2 - 4 = (x - 2)(x + 2)$, so the first fraction is $\dfrac{x^2 + 2x + 4}{x + 2}$.`,
      r`**Subtract over the common denominator.** $\dfrac{(x^2 + 2x + 4) - (x^2 + k)}{x + 2} = \dfrac{2x + 4 - k}{x + 2}$.`,
      r`**Match.** $2x + 4 - k = 2x$, so $k = 4$.`,
      r`**Check at $x = 0$.** $\dfrac{-8}{-4} - \dfrac{4}{2} = 2 - 2 = 0$, and $\dfrac{0}{2} = 0$. ✓ Choice C.`,
    ],
    why: [
      r`$-4$ forgets to distribute the minus sign to $k$, writing $2x + 4 + k = 2x$; the whole numerator $x^2 + k$ is subtracted.`,
      r`0 leaves out the 4 from $x^2 + 2x + 4$, the quotient of the difference of cubes, so it solves $2x - k = 2x$.`,
      r`Correct. $(x^2 + 2x + 4) - (x^2 + 4) = 2x$.`,
      r`8 copies the constant of $x^3 - 8$ into the quotient, writing $x^2 + 2x + 8$; the quotient's constant is $2^2 = 4$.`,
    ],
    concept: 'Factor a difference of cubes with a³ − b³ = (a − b)(a² + ab + b²), cancel the common factor, then subtract numerators over the common denominator.',
    strategy: 'Simplify the first fraction to (x² + 2x + 4)/(x + 2), subtract the second numerator in parentheses, and match with 2x.',
    trap: 'Forgetting to distribute the minus sign, or misremembering the quotient of x³ − 8.',
    remember: 'x³ − 8 = (x − 2)(x² + 2x + 4).',
    meta: { concepts: ['the difference of cubes', 'simplifying rational expressions', 'subtracting rational expressions', 'matching to find a constant'], twist: 'After simplifying and subtracting, the student must match 2x + 4 − k with 2x to find k.', mistakes: ['Forgets to distribute the minus sign to k.', 'Forgets the 4 in x² + 2x + 4.', null, 'Uses the 8 from x³ − 8 as the constant of the quotient.'], review: teacher('k = 4 makes the expression equal 2x/(x + 2) at several x; k = −4, 0 and 8 do not.') },
    check: () => {
      const f = (k: number) => (x: number) => (x ** 3 - 8) / (x * x - 4) - (x * x + k) / (x + 2); const g = (x: number) => (2 * x) / (x + 2);
      return eqv(f(4), g, [0, 1, 3, -1, 5]) && ![-4, 0, 8].some((k) => eqv(f(k), g, [0, 1, 3, -1, 5]));
    },
  },
  {
    id: 'm-equiv-n22',
    stem: r`For $x > 0$, $\left(\sqrt{x} + k\right)^2 = x + 10\sqrt{x} + m$, where $k$ and $m$ are constants. What is the value of $m$?`,
    choices: [r`$5$`, r`$10$`, r`$25$`, r`$100$`], answer: 2,
    steps: [
      r`**Use the square of a sum.** $(a + b)^2 = a^2 + 2ab + b^2$, with $a = \sqrt{x}$ and $b = k$.`,
      r`**Expand.** $\left(\sqrt{x}\right)^2 + 2k\sqrt{x} + k^2 = x + 2k\sqrt{x} + k^2$.`,
      r`**Match the middle terms to find $k$.** $2k = 10$, so $k = 5$.`,
      r`**Find $m$.** $m = k^2 = 25$: choice C. Check at $x = 4$: $(2 + 5)^2 = 49$ and $4 + 20 + 25 = 49$. ✓`,
    ],
    why: [
      r`5 is the value of $k$, found from the middle term; the question asks for $m$, the constant term.`,
      r`10 reads the middle coefficient as $m$; the constant term of the square is $k^2$, not $2k$.`,
      r`Correct. $2k = 10$ gives $k = 5$, and $m = k^2 = 25$.`,
      r`100 squares the middle coefficient 10 instead of half of it; the middle term is $2k\sqrt{x}$, so $k$ is half of 10.`,
    ],
    concept: 'The square of a sum has three terms: a² + 2ab + b². The middle term carries 2ab.',
    strategy: 'Expand with a = √x and b = k, match the √x terms to find k, then square k.',
    trap: 'Squaring 10 instead of half of 10, or stopping at k.',
    remember: '(√x + k)² = x + 2k√x + k².',
    meta: { concepts: ['the square of a sum', 'radicals as terms', 'matching coefficients'], twist: 'After finding k = 5 from the middle term, the student must square it to get m.', mistakes: ['Answers k = 5 instead of m.', 'Reads the middle coefficient 10 as m.', null, 'Squares 10 instead of half of 10.'], review: teacher('(√x + 5)² = x + 10√x + 25 at several x > 0.') },
    check: () => {
      const k = 10 / 2; const m = k * k;
      return m === 25 && eqv((x) => (Math.sqrt(x) + k) ** 2, (x) => x + 10 * Math.sqrt(x) + m) && 10 ** 2 === 100;
    },
  },
  {
    id: 'm-equiv-n28',
    stem: r`For $x \neq 2$, the expression $\dfrac{x^3 - k}{x - 2}$ is equivalent to $x^2 + bx + c$, where $k$, $b$ and $c$ are constants. What is the value of $c - b$?`,
    choices: [r`$2$`, r`$4$`, r`$6$`, r`$8$`], answer: 0,
    steps: [
      r`**Find $k$.** The quotient is a polynomial, so $x - 2$ divides $x^3 - k$ exactly, and $x^3 - k = 0$ at $x = 2$: $k = 8$.`,
      r`**Factor the difference of cubes.** $x^3 - 8 = (x - 2)(x^2 + 2x + 4)$.`,
      r`**Cancel.** For $x \neq 2$, $\dfrac{x^3 - 8}{x - 2} = x^2 + 2x + 4$, so $b = 2$ and $c = 4$.`,
      r`**Answer.** $c - b = 4 - 2 = 2$: choice A. Check by multiplying back: $(x - 2)(x^2 + 2x + 4) = x^3 - 8$. ✓`,
    ],
    why: [
      r`Correct. $k = 8$, the quotient is $x^2 + 2x + 4$, and $c - b = 4 - 2 = 2$.`,
      r`4 leaves out the middle term $2x$ of the quotient, so it uses $b = 0$ and $c = 4$.`,
      r`6 uses the sum-of-cubes factor $x^2 - 2x + 4$, so it uses $b = -2$; that factor goes with $x^3 + 8$.`,
      r`8 is the value of $k$, found in the first step, not $c - b$.`,
    ],
    concept: 'If dividing by x − r leaves no remainder, the dividend is 0 at x = r. A difference of cubes factors as (a − b)(a² + ab + b²).',
    strategy: 'Use x = 2 to find k = 8, factor x³ − 8, cancel x − 2, then read b and c.',
    trap: 'Using the sum-of-cubes sign pattern, or dropping the middle term.',
    remember: 'x³ − 8 = (x − 2)(x² + 2x + 4): the signs in the quadratic are both +.',
    meta: { concepts: ['the factor theorem', 'the difference of cubes', 'polynomial division', 'reading coefficients'], twist: 'After finding k = 8 and dividing, the student must read b and c and subtract them.', mistakes: [null, 'Forgets the middle term 2x, so b = 0.', 'Uses the sum-of-cubes factor x² − 2x + 4, so b = −2.', 'Answers k = 8 instead of c − b.'], review: teacher('k = 8; (x³ − 8)/(x − 2) = x² + 2x + 4 at several x, and 4 − 2 = 2.') },
    check: () => {
      const k = 2 ** 3; const [b, c] = [2, 4];
      return k === 8 && eqv((x) => (x ** 3 - k) / (x - 2), (x) => x * x + b * x + c) && c - b === 2 && c - 0 === 4 && c - -2 === 6;
    },
  },
  {
    id: 'm-equiv-n29',
    stem: r`For positive numbers $x$ and $y$, $x^{\frac{1}{3}} y^{\frac{1}{2}} = k$, where $k$ is a positive constant, and $x^2y^3 = 64$. What is the value of $k$?`,
    answer: ['2'],
    steps: [
      r`**Find the power that links the two expressions.** Raising $x^{\frac{1}{3}}$ to the 6th power gives $x^2$, and raising $y^{\frac{1}{2}}$ to the 6th power gives $y^3$.`,
      r`**Raise both sides to the 6th power.** $\left(x^{\frac{1}{3}}y^{\frac{1}{2}}\right)^6 = x^2y^3$, so $k^6 = 64$.`,
      r`**Solve.** $k^6 = 64 = 2^6$, and $k > 0$, so $k = 2$.`,
      r`**Check.** $x = 8$ and $y = 1$ give $x^2y^3 = 64$ and $x^{\frac{1}{3}}y^{\frac{1}{2}} = 2 \cdot 1 = 2$. ✓`,
    ],
    why: [
      r`8: this takes the square root of 64, as if squaring $k$ gave $x^2y^3$; squaring gives $x^{\frac{2}{3}}y$.`,
      r`4: this takes the cube root of 64, as if cubing $k$ gave $x^2y^3$; cubing gives $x y^{\frac{3}{2}}$.`,
      r`$\frac{32}{3}$: this divides 64 by 6 instead of taking the 6th root; raising to a power is undone by a root.`,
    ],
    concept: 'Raising a product of powers to a power multiplies each exponent. Choose the power that turns one expression into the other.',
    strategy: 'The 6th power turns x^(1/3) y^(1/2) into x²y³, so k⁶ = 64. Take the 6th root.',
    trap: 'Using the 2nd or 3rd power, or dividing by 6 instead of taking a root.',
    remember: '(x^(1/3) y^(1/2))⁶ = x² y³.',
    meta: { concepts: ['power of a product', 'rational exponents', 'solving a power equation for a constant'], twist: 'After seeing that the 6th power links the expressions, the student must take the 6th root of 64.', review: teacher('x = 8 and y = 1 give x^(1/3) y^(1/2) = 2 and x²y³ = 64; so do x = 1 and y = 4.') },
    check: () => {
      const k = 64 ** (1 / 6);
      return near(k, 2) && [[8, 1], [1, 4]].every(([x, y]) => near(x * x * y ** 3, 64) && near(Math.cbrt(x) * Math.sqrt(y), k)) && near(Math.sqrt(64), 8) && near(Math.cbrt(64), 4);
    },
  },
  {
    id: 'm-equiv-n32',
    stem: r`The expression $(x^2 - 3x)^2 - k(x^2 - 3x)$, where $k$ is a constant, has $x - 4$ as a factor. Which of the following is equivalent to the expression?`,
    choices: [r`$x(x - 3)(x - 4)(x + 1)$`, r`$x(x - 3)(x + 4)(x - 1)$`, r`$(x^2 - 3x - 2)^2$`, r`$x(x - 3)(x - 4)^2$`], answer: 0,
    steps: [
      r`**Find $k$.** A factor $x - 4$ means the expression is 0 at $x = 4$. There $x^2 - 3x = 4$, so $16 - 4k = 0$ and $k = 4$.`,
      r`**Treat the repeated chunk as one quantity.** With $u = x^2 - 3x$, the expression is $u^2 - 4u = u(u - 4)$.`,
      r`**Substitute back and factor.** $(x^2 - 3x)(x^2 - 3x - 4) = x(x - 3)(x - 4)(x + 1)$.`,
      r`**Answer.** Choice A. Check at $x = 1$: $(-2)^2 - 4(-2) = 12$, and $1(-2)(-3)(2) = 12$. ✓`,
    ],
    why: [
      r`Correct. With $k = 4$, $u(u - 4) = x(x - 3)(x - 4)(x + 1)$.`,
      r`This factors $x^2 - 3x - 4$ with the signs reversed; $(x + 4)(x - 1) = x^2 + 3x - 4$, which has the wrong middle term.`,
      r`$(x^2 - 3x - 2)^2$ expands with a constant term of $+4$, but the expression has no constant term, since both parts contain the factor $x$.`,
      r`$(x - 4)^2 = x^2 - 8x + 16$, not $x^2 - 3x - 4$; the factor $x - 4$ appears only once.`,
    ],
    concept: 'A factor x − r means the expression is 0 at x = r. A repeated chunk can be replaced by one letter to factor.',
    strategy: 'Use x = 4 to find k, then factor u² − 4u = u(u − 4), substitute back, and factor each quadratic.',
    trap: 'Reversing the signs when factoring x² − 3x − 4.',
    remember: 'x² − 3x − 4 = (x − 4)(x + 1): the numbers multiply to −4 and add to −3.',
    meta: { concepts: ['the factor theorem', 'substitution to factor a quartic', 'factoring quadratics'], twist: 'After finding k = 4 from the given factor, the student must substitute back and factor completely.', mistakes: [null, 'Factors x² − 3x − 4 with the signs reversed.', 'Completes a square that is not there, adding a constant term.', 'Treats x − 4 as a repeated factor.'], review: teacher('k = 4; x(x − 3)(x − 4)(x + 1) matches the expression at several x, and the other choices do not.') },
    check: () => {
      const k = (4 * 4) / 4; const f = (x: number) => (x * x - 3 * x) ** 2 - k * (x * x - 3 * x);
      return k === 4 && eqv(f, (x) => x * (x - 3) * (x - 4) * (x + 1)) && !eqv(f, (x) => x * (x - 3) * (x + 4) * (x - 1)) && !eqv(f, (x) => (x * x - 3 * x - 2) ** 2) && !eqv(f, (x) => x * (x - 3) * (x - 4) ** 2);
    },
  },
  {
    id: 'm-equiv-n34',
    stem: r`For $x > 0$, $x^{\frac{3}{4}} = 2k$ and $x^{-\frac{1}{2}} = \dfrac{k}{16}$, where $k$ is a constant. What is the value of $x^{-\frac{1}{2}}$?`,
    answer: ['1/4', '.25', '0.25'],
    steps: [
      r`**Use one base for both powers.** Let $t = x^{\frac{1}{4}}$. Then $x^{\frac{3}{4}} = t^3$ and $x^{-\frac{1}{2}} = t^{-2}$.`,
      r`**Remove $k$.** From the second equation, $k = 16t^{-2} = \dfrac{16}{t^2}$. Substituting into the first: $t^3 = \dfrac{32}{t^2}$, so $t^5 = 32$ and $t = 2$.`,
      r`**Find $x$ and $k$.** $x = t^4 = 16$ and $k = \dfrac{t^3}{2} = 4$.`,
      r`**Answer.** $x^{-\frac{1}{2}} = \dfrac{1}{\sqrt{16}} = \dfrac{1}{4}$. Check: $\dfrac{k}{16} = \dfrac{4}{16} = \dfrac{1}{4}$. ✓`,
    ],
    why: [
      r`4: this is $x^{\frac{1}{2}} = \sqrt{16}$ (and also the value of $k$); the negative exponent means taking the reciprocal.`,
      r`16: this is the value of $x$ itself, not $x^{-\frac{1}{2}}$.`,
      r`$-4$: this reads the negative exponent as a negative value; a negative exponent gives a reciprocal, which is positive here.`,
    ],
    concept: 'Fractional exponents with a common denominator can be written as powers of one base, such as x^(1/4).',
    strategy: 'Let t = x^(1/4), eliminate k between the two equations, solve t⁵ = 32, then evaluate x^(−1/2).',
    trap: 'Reporting x^(1/2) or k instead of the reciprocal.',
    remember: 'A negative exponent takes a reciprocal: x^(−1/2) = 1/√x.',
    meta: { concepts: ['rational and negative exponents', 'eliminating a constant between two equations', 'substitution with a common base'], twist: 'After eliminating k, the student must solve t⁵ = 32 and then take a reciprocal square root.', review: teacher('x = 16 and k = 4: 16^(3/4) = 8 = 2k and 16^(−1/2) = 1/4 = k/16; t⁵ = 32 has one positive root.') },
    check: () => {
      const ts = roots((t) => t ** 5 - 32, 0.1, 10); const t = ts[0]; const x = t ** 4, k = t ** 3 / 2;
      return ts.length === 1 && near(x, 16, 1e-6) && near(k, 4, 1e-6) && near(x ** -0.5, 0.25, 1e-6) && near(k / 16, 0.25, 1e-6);
    },
  },
  {
    id: 'm-equiv-n35',
    stem: r`The expression $k - (x - 4)^2$, where $k$ is a constant, equals 0 when $x = 1$. Which of the following is equivalent to the expression?`,
    choices: [r`$(x - 1)(x - 7)$`, r`$(-1 - x)(x - 1)$`, r`$(7 - x)(x + 1)$`, r`$(7 - x)(x - 1)$`], answer: 3,
    steps: [
      r`**Find $k$.** At $x = 1$: $k - (1 - 4)^2 = k - 9 = 0$, so $k = 9$.`,
      r`**Recognize a difference of squares.** $9 - (x - 4)^2 = 3^2 - (x - 4)^2 = \big(3 - (x - 4)\big)\big(3 + (x - 4)\big)$.`,
      r`**Simplify each factor.** $3 - x + 4 = 7 - x$ and $3 + x - 4 = x - 1$.`,
      r`**Answer.** $(7 - x)(x - 1)$: choice D. Check at $x = 4$: $9 - 0 = 9$ and $(3)(3) = 9$. ✓`,
    ],
    why: [
      r`$(x - 1)(x - 7)$ has the opposite sign of the expression: it equals $(x - 4)^2 - 9$, which is $-9$ at $x = 4$, not 9.`,
      r`This forgets to distribute the minus sign to the $-4$, using $3 - x - 4$ instead of $3 - x + 4$ for the first factor.`,
      r`This uses $3 + (x + 4)$ for the second factor; the binomial is $x - 4$, so that factor is $x - 1$, not $x + 1$.`,
      r`Correct. With $k = 9$, $(7 - x)(x - 1) = -x^2 + 8x - 7 = 9 - (x^2 - 8x + 16)$.`,
    ],
    concept: 'A number minus a square is a difference of squares: A² − B² = (A − B)(A + B), with B a whole binomial.',
    strategy: 'Use x = 1 to find k = 9, then factor 3² − (x − 4)², keeping x − 4 in parentheses.',
    trap: 'Not distributing the minus sign over (x − 4), or reversing the overall sign.',
    remember: 'Keep the binomial in parentheses: 3 − (x − 4) = 7 − x.',
    meta: { concepts: ['finding a constant from a zero', 'the difference of squares with a binomial', 'distributing a minus sign'], twist: 'After finding k = 9 from the zero at x = 1, the student must factor the difference of squares with a binomial.', mistakes: ['Reverses the overall sign, writing (x − 4)² − 9.', 'Forgets to distribute the minus sign to the −4.', 'Uses x + 4 instead of x − 4 in the second factor.', null], review: teacher('k = 9; (7 − x)(x − 1) matches 9 − (x − 4)² at several x, and the other choices do not.') },
    check: () => {
      const k = (1 - 4) ** 2; const f = (x: number) => k - (x - 4) ** 2;
      return k === 9 && eqv(f, (x) => (7 - x) * (x - 1)) && !eqv(f, (x) => (x - 1) * (x - 7)) && !eqv(f, (x) => (-1 - x) * (x - 1)) && !eqv(f, (x) => (7 - x) * (x + 1));
    },
  },
  {
    id: 'm-equiv-n36',
    stem: r`For $x > 0$, $x^{\frac{2}{3}} = k$ and $x^{\frac{1}{2}} = 2k - 24$, where $k$ is a constant. What is the value of $x^{\frac{1}{2}}$?`,
    answer: ['8'],
    steps: [
      r`**Use one base for both powers.** Let $t = x^{\frac{1}{6}}$. Then $x^{\frac{2}{3}} = t^4$ and $x^{\frac{1}{2}} = t^3$.`,
      r`**Remove $k$.** $k = t^4$, so the second equation is $t^3 = 2t^4 - 24$, or $2t^4 - t^3 - 24 = 0$.`,
      r`**Solve.** $t = 2$ works: $2(16) - 8 - 24 = 0$. For $t > 0$ the left side increases once $t$ passes $\frac{3}{8}$ and is negative before that, so $t = 2$ is the only positive solution.`,
      r`**Answer.** $x^{\frac{1}{2}} = t^3 = 8$. Check: $x = 64$, $k = 64^{\frac{2}{3}} = 16$ and $2(16) - 24 = 8 = \sqrt{64}$. ✓`,
    ],
    why: [
      r`16: this is the value of $k = x^{\frac{2}{3}}$, not $x^{\frac{1}{2}}$.`,
      r`64: this is the value of $x$ itself; the question asks for its square root.`,
      r`2: this is $t = x^{\frac{1}{6}}$, the base used to solve; $x^{\frac{1}{2}}$ is $t^3$.`,
    ],
    concept: 'Fractional exponents with denominators 3 and 2 can both be written as powers of x^(1/6).',
    strategy: 'Let t = x^(1/6), so the equations become k = t⁴ and t³ = 2k − 24. Eliminate k and solve for t.',
    trap: 'Reporting k, x or t instead of x^(1/2).',
    remember: 'x^(2/3) = (x^(1/6))⁴ and x^(1/2) = (x^(1/6))³.',
    meta: { concepts: ['rational exponents', 'eliminating a constant between two equations', 'substitution with a common base'], twist: 'After eliminating k, the student must solve a quartic in t = x^(1/6) and then report t³.', review: teacher('x = 64 and k = 16 satisfy both equations; 2t⁴ − t³ − 24 has one positive root, t = 2.') },
    check: () => {
      const ts = roots((t) => 2 * t ** 4 - t ** 3 - 24, 0.01, 10); const t = ts[0]; const x = t ** 6, k = t ** 4;
      return ts.length === 1 && near(t, 2, 1e-6) && near(x ** (2 / 3), k, 1e-6) && near(Math.sqrt(x), 2 * k - 24, 1e-6) && near(Math.sqrt(x), 8, 1e-6);
    },
  },
  {
    id: 'm-equiv-n37',
    stem: r`For $x \neq -3$, the expression $\dfrac{x - 2}{x + 3} + \dfrac{k}{x + 3}$, where $k$ is a constant, is equivalent to 1. Which of the following is equivalent to $\dfrac{x - 2}{x + 3} - \dfrac{k}{x + 3}$?`,
    choices: [r`$\dfrac{x - 7}{x + 3}$`, r`$1$`, r`$\dfrac{x - 7}{2x + 6}$`, r`$x - 7$`], answer: 0,
    steps: [
      r`**Find $k$.** Same denominator: $\dfrac{x - 2 + k}{x + 3} = 1$ means $x - 2 + k = x + 3$, so $k = 5$.`,
      r`**Subtract instead.** $\dfrac{x - 2}{x + 3} - \dfrac{5}{x + 3} = \dfrac{x - 2 - 5}{x + 3}$.`,
      r`**Simplify.** $\dfrac{x - 7}{x + 3}$: choice A.`,
      r`**Check at $x = 0$.** $-\dfrac{2}{3} - \dfrac{5}{3} = -\dfrac{7}{3}$, and $\dfrac{-7}{3}$. ✓`,
    ],
    why: [
      r`Correct. $k = 5$, and subtracting gives $\dfrac{x - 2 - 5}{x + 3} = \dfrac{x - 7}{x + 3}$.`,
      r`1 uses $k = -5$, a sign slip when solving $x - 2 + k = x + 3$; then subtracting $-5$ gives back $\frac{x + 3}{x + 3}$.`,
      r`This combines the denominators as well as the numerators; fractions with the same denominator keep that denominator.`,
      r`$x - 7$ drops the denominator $x + 3$; only the numerators are combined, and the denominator stays.`,
    ],
    concept: 'Fractions with the same denominator add or subtract by combining the numerators; the denominator stays.',
    strategy: 'Use the sum to find k = 5, then subtract the numerators over the same denominator.',
    trap: 'Adding the denominators, or dropping them.',
    remember: 'a/c − b/c = (a − b)/c.',
    meta: { concepts: ['adding and subtracting rational expressions', 'finding a constant from an identity'], twist: 'After finding k = 5 from the sum, the student must form the difference instead.', mistakes: [null, 'Uses k = −5, a sign slip when solving for k.', 'Adds the denominators as well as the numerators.', 'Drops the denominator x + 3.'], review: teacher('k = 5; the difference equals (x − 7)/(x + 3) at several x, and the other choices do not.') },
    check: () => {
      const k = 3 + 2; const f = (x: number) => (x - 2) / (x + 3) - k / (x + 3);
      return k === 5 && eqv((x) => (x - 2) / (x + 3) + k / (x + 3), () => 1) && eqv(f, (x) => (x - 7) / (x + 3)) && !eqv(f, () => 1) && !eqv(f, (x) => (x - 7) / (2 * x + 6)) && !eqv(f, (x) => x - 7);
    },
  },
  {
    id: 'm-equiv-n39',
    stem: r`For $x > 0$ and $y > 0$, $\sqrt{kx^4y^6} = 3x^2y^3\sqrt{2}$, where $k$ is a positive constant. Which of the following is equivalent to $\sqrt{2kx^4y^6}$?`,
    choices: [r`$6x^2y^3$`, r`$6x^2y^3\sqrt{2}$`, r`$36x^2y^3$`, r`$6x^4y^6$`], answer: 0,
    steps: [
      r`**Find $k$.** Square both sides: $kx^4y^6 = 9x^4y^6 \cdot 2 = 18x^4y^6$, so $k = 18$.`,
      r`**Form the new radicand.** $2k = 36$, so the expression is $\sqrt{36x^4y^6}$.`,
      r`**Take the square root of each factor.** $\sqrt{36} = 6$, $\sqrt{x^4} = x^2$ and $\sqrt{y^6} = y^3$ (halve each exponent).`,
      r`**Answer.** $6x^2y^3$: choice A. Every factor is a perfect square, so no radical is left.`,
    ],
    why: [
      r`Correct. $k = 18$, so $\sqrt{36x^4y^6} = 6x^2y^3$, with nothing left under the radical.`,
      r`This keeps a $\sqrt{2}$ that is no longer there; $36$ is a perfect square, so its square root is the whole number 6.`,
      r`36 is the radicand, not its square root; $\sqrt{36} = 6$ must come out of the radical.`,
      r`This takes the square root of 36 but forgets to halve the exponents: $\sqrt{x^4} = x^2$ and $\sqrt{y^6} = y^3$.`,
    ],
    concept: 'The square root of a product is the product of the square roots. For powers, halve the exponent.',
    strategy: 'Square the given equation to find k = 18, then simplify √(36x⁴y⁶) factor by factor.',
    trap: 'Leaving a √2 behind, or forgetting to halve the exponents.',
    remember: '√(x⁴) = x² and √(y⁶) = y³ for positive x and y.',
    meta: { concepts: ['simplifying radicals', 'squaring both sides to find a constant', 'powers under a square root'], twist: 'After finding k = 18, the student must form 2k = 36 and simplify the new radical completely.', mistakes: [null, 'Keeps a √2 that is no longer there, though 36 is a perfect square.', 'Forgets to take the square root of 36.', 'Takes the square root of 36 but forgets to halve the exponents.'], review: teacher('k = 18; √(36x⁴y⁶) = 6x²y³ at several points, and the other choices differ.') },
    check: () => {
      const k = 9 * 2; const pts = [[1.5, 2], [0.7, 1.3], [2.4, 0.9]];
      const f = (x: number, y: number) => Math.sqrt(2 * k * x ** 4 * y ** 6);
      return k === 18 && pts.every(([x, y]) => near(Math.sqrt(k * x ** 4 * y ** 6), 3 * x * x * y ** 3 * Math.SQRT2) && near(f(x, y), 6 * x * x * y ** 3) && !near(f(x, y), 6 * x * x * y ** 3 * Math.SQRT2) && !near(f(x, y), 36 * x * x * y ** 3) && !near(f(x, y), 6 * x ** 4 * y ** 6));
    },
  },
  {
    id: 'm-equiv-n40',
    stem: r`For $x > 3$, the expression $\dfrac{2}{x - 3} - \dfrac{k}{x^2 - 9}$, where $k$ is a constant, is equivalent to $\dfrac{2}{x + 3}$. What is the value of $k$?`,
    choices: [r`$-12$`, r`$0$`, r`$6$`, r`$12$`], answer: 3,
    steps: [
      r`**Use the common denominator.** $x^2 - 9 = (x - 3)(x + 3)$, so $\dfrac{2}{x - 3} = \dfrac{2(x + 3)}{x^2 - 9}$, and the expression is $\dfrac{2x + 6 - k}{x^2 - 9}$.`,
      r`**Rewrite the target over the same denominator.** $\dfrac{2}{x + 3} = \dfrac{2(x - 3)}{x^2 - 9} = \dfrac{2x - 6}{x^2 - 9}$.`,
      r`**Match the numerators.** $2x + 6 - k = 2x - 6$, so $k = 12$.`,
      r`**Check at $x = 5$.** $1 - \dfrac{12}{16} = \dfrac{1}{4}$, and $\dfrac{2}{8} = \dfrac{1}{4}$. ✓ Choice D.`,
    ],
    why: [
      r`$-12$ makes a sign error when matching, solving $6 - k = -6$ as $k = -12$; subtracting $k$ must turn $+6$ into $-6$.`,
      r`0 subtracts the numerators without a common denominator, $2 - k = 2$; the fractions have different denominators.`,
      r`6 matches $2x + 6 - k$ with $2x$, forgetting to multiply the target's numerator 2 by $x - 3$.`,
      r`Correct. With $k = 12$, $\dfrac{2x - 6}{x^2 - 9} = \dfrac{2(x - 3)}{(x - 3)(x + 3)} = \dfrac{2}{x + 3}$.`,
    ],
    concept: 'Rational expressions are equal when, over the same denominator, their numerators are equal.',
    strategy: 'Rewrite both sides over x² − 9 and match the numerators: 2x + 6 − k = 2x − 6.',
    trap: 'Rewriting only one side over the common denominator.',
    remember: 'Both sides need the same denominator before numerators are matched.',
    meta: { concepts: ['factoring a difference of squares', 'subtracting rational expressions', 'matching to find a constant'], twist: 'After combining the left side, the student must also rewrite the target over x² − 9 before matching.', mistakes: ['Makes a sign error when solving 6 − k = −6.', 'Subtracts the numerators without a common denominator.', "Forgets to multiply the target's numerator by x − 3.", null], review: teacher('k = 12 makes the expression equal 2/(x + 3) at several x > 3; k = −12, 0 and 6 do not.') },
    check: () => {
      const f = (k: number) => (x: number) => 2 / (x - 3) - k / (x * x - 9); const g = (x: number) => 2 / (x + 3);
      return eqv(f(12), g, [3.5, 4, 5, 7.5]) && ![-12, 0, 6].some((k) => eqv(f(k), g, [3.5, 4, 5, 7.5]));
    },
  },
  {
    id: 'm-equiv-n44',
    stem: r`The expression $(x^2 - 4x)(x + 2) - x(x^2 - k)$, where $k$ is a constant, is equivalent to $-2x^2$. What is the value of $k$?`,
    choices: [r`$-8$`, r`$-2$`, r`$0$`, r`$8$`], answer: 3,
    steps: [
      r`**Expand the product.** $(x^2 - 4x)(x + 2) = x^3 + 2x^2 - 4x^2 - 8x = x^3 - 2x^2 - 8x$.`,
      r`**Expand the second part.** $x(x^2 - k) = x^3 - kx$.`,
      r`**Subtract all of it.** $x^3 - 2x^2 - 8x - x^3 + kx = -2x^2 + (k - 8)x$.`,
      r`**Match.** The $x$ term must vanish: $k - 8 = 0$, so $k = 8$: choice D.`,
    ],
    why: [
      r`$-8$ writes $-x(x^2 - k)$ as $-x^3 - kx$, missing that the minus sign turns $-kx$ into $+kx$.`,
      r`$-2$ is the coefficient of $x^2$ in the result, not the constant $k$ that makes the $x$ term vanish.`,
      r`0 leaves out the product $-4x \cdot 2 = -8x$ when expanding, so it sees no $x$ term to cancel.`,
      r`Correct. With $k = 8$, the $-8x$ and $+8x$ cancel and only $-2x^2$ is left.`,
    ],
    concept: 'Expand each product fully, then subtract every term of the second part. Matching a polynomial means every coefficient agrees.',
    strategy: 'Expand both parts, collect terms, and choose k so that the x term disappears.',
    trap: 'Not distributing the minus sign, or missing a product when expanding.',
    remember: '−x(x² − k) = −x³ + kx.',
    meta: { concepts: ['multiplying polynomials', 'subtracting polynomials', 'matching coefficients to find a constant'], twist: 'After expanding and subtracting, the student must make the x term vanish to find k.', mistakes: ['Forgets that the minus sign turns −kx into +kx.', 'Answers the x² coefficient, −2, instead of k.', 'Forgets the product −4x · 2 when expanding.', null], review: teacher('k = 8 makes the expression equal −2x² at several x; k = −8, −2 and 0 do not.') },
    check: () => {
      const f = (k: number) => (x: number) => (x * x - 4 * x) * (x + 2) - x * (x * x - k);
      return eqv(f(8), (x) => -2 * x * x) && ![-8, -2, 0].some((k) => eqv(f(k), (x) => -2 * x * x));
    },
  },
  {
    id: 'm-equiv-n45',
    stem: r`For $x > 0$, the expression $\dfrac{x^{\frac{2}{3}} \cdot \sqrt{x}}{\sqrt[3]{x^k}}$, where $k$ is a constant, is equivalent to $x\sqrt{x}$. What is the value of $k$?`,
    choices: [r`$-\frac{7}{2}$`, r`$-1$`, r`$-\frac{1}{3}$`, r`$1$`], answer: 1,
    steps: [
      r`**Write every factor as a power of $x$.** $\sqrt{x} = x^{\frac{1}{2}}$, $\sqrt[3]{x^k} = x^{\frac{k}{3}}$ and $x\sqrt{x} = x^{\frac{3}{2}}$.`,
      r`**Combine the exponents.** $\frac{2}{3} + \frac{1}{2} - \frac{k}{3} = \frac{7}{6} - \frac{k}{3}$.`,
      r`**Match.** $\frac{7}{6} - \frac{k}{3} = \frac{3}{2} = \frac{9}{6}$, so $\frac{k}{3} = -\frac{2}{6} = -\frac{1}{3}$ and $k = -1$.`,
      r`**Check at $x = 64$.** $\dfrac{16 \cdot 8}{\sqrt[3]{64^{-1}}} = \dfrac{128}{\frac{1}{4}} = 512$, and $64\sqrt{64} = 512$. ✓ Choice B.`,
    ],
    why: [
      r`$-\frac{7}{2}$ multiplies the first two exponents, $\frac{2}{3} \cdot \frac{1}{2} = \frac{1}{3}$, instead of adding them, then solves $\frac{1}{3} - \frac{k}{3} = \frac{3}{2}$.`,
      r`Correct. With $k = -1$, the exponents give $\frac{2}{3} + \frac{1}{2} + \frac{1}{3} = \frac{3}{2}$.`,
      r`$-\frac{1}{3}$ treats $\sqrt[3]{x^k}$ as $x^k$, dropping the cube root, so it solves $\frac{7}{6} - k = \frac{3}{2}$.`,
      r`1 adds $\frac{k}{3}$ instead of subtracting it; dividing by a power subtracts its exponent.`,
    ],
    concept: 'Write every root as a fractional power. Multiplying adds exponents, dividing subtracts them, and x√x = x^(3/2).',
    strategy: 'Turn every factor into a power of x, write the total exponent in terms of k, and set it equal to 3/2.',
    trap: 'Dropping the cube root on x^k, or adding where you should subtract.',
    remember: '∛(x^k) = x^(k/3); dividing by it subtracts k/3.',
    meta: { concepts: ['rational exponents', 'the quotient of powers', 'solving a linear equation for a constant'], twist: 'After writing the total exponent as 7/6 − k/3, the student must rewrite x√x as x^(3/2) and solve.', mistakes: ['Multiplies the first two exponents instead of adding them.', null, 'Treats ∛(x^k) as x^k, dropping the cube root.', 'Adds k/3 instead of subtracting it when dividing.'], review: teacher('k = −1 makes the expression equal x√x at several x > 0; the other choices do not.') },
    check: () => {
      const f = (k: number) => (x: number) => (x ** (2 / 3) * Math.sqrt(x)) / Math.cbrt(x ** k);
      return eqv(f(-1), (x) => x * Math.sqrt(x)) && ![-3.5, -1 / 3, 1].some((k) => eqv(f(k), (x) => x * Math.sqrt(x))) && near(1 / 3 - -3.5 / 3, 1.5) && near(7 / 6 - -1 / 3, 1.5) && near(7 / 6 + 1 / 3, 1.5);
    },
  },
  {
    id: 'm-equiv-n46',
    stem: r`For $x > 0$, the expression $\dfrac{x^2 - k}{x^2 + 5x + 6}$, where $k$ is a constant, is equivalent to $\dfrac{x - 3}{x + 2}$. What is the value of $k$?`,
    choices: [r`$-9$`, r`$3$`, r`$6$`, r`$9$`], answer: 3,
    steps: [
      r`**Factor the denominator.** $x^2 + 5x + 6 = (x + 2)(x + 3)$.`,
      r`**Rewrite the target over the same denominator.** $\dfrac{x - 3}{x + 2} = \dfrac{(x - 3)(x + 3)}{(x + 2)(x + 3)} = \dfrac{x^2 - 9}{x^2 + 5x + 6}$.`,
      r`**Match the numerators.** $x^2 - k = x^2 - 9$, so $k = 9$: choice D.`,
      r`**Check at $x = 1$.** $\dfrac{1 - 9}{12} = -\dfrac{2}{3}$, and $\dfrac{-2}{3}$. ✓`,
    ],
    why: [
      r`$-9$ writes $(x - 3)(x + 3)$ as $x^2 + 9$, a sign error; the product of a sum and a difference is $x^2 - 9$.`,
      r`3 matches $x^2 - k$ with $x - 3$, forgetting that the target must first be multiplied by $\frac{x + 3}{x + 3}$.`,
      r`6 matches $k$ with the constant of the denominator, $x^2 + 5x + 6$, which plays a different role.`,
      r`Correct. With $k = 9$, $\dfrac{(x - 3)(x + 3)}{(x + 2)(x + 3)} = \dfrac{x - 3}{x + 2}$.`,
    ],
    concept: 'A rational expression simplifies by canceling common factors. Reverse it by multiplying top and bottom by the missing factor.',
    strategy: 'Factor the denominator, multiply (x − 3)/(x + 2) by (x + 3)/(x + 3), and match the numerators.',
    trap: 'A sign error in (x − 3)(x + 3), or matching the wrong constant.',
    remember: '(x − 3)(x + 3) = x² − 9.',
    meta: { concepts: ['factoring quadratics', 'equivalent rational expressions', 'the difference of squares'], twist: 'After factoring the denominator, the student must find the missing factor x + 3 and multiply it back in.', mistakes: ['Writes (x − 3)(x + 3) as x² + 9, a sign error.', 'Matches x² − k with x − 3 without multiplying by the missing factor.', 'Matches k with the constant of the denominator.', null], review: teacher('k = 9 makes the expressions agree at several x > 0; k = −9, 3 and 6 do not.') },
    check: () => {
      const f = (k: number) => (x: number) => (x * x - k) / (x * x + 5 * x + 6); const g = (x: number) => (x - 3) / (x + 2);
      return eqv(f(9), g) && ![-9, 3, 6].some((k) => eqv(f(k), g));
    },
  },
];
