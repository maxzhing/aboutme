/**
 * Nonlinear equations in one variable and systems (nleq), brought to the Stellify question standard as patches
 * (same ids). Medium questions keep their content, with the mistake behind each wrong choice, a review and an
 * independent check recorded. Hard tiers that already worked with a constant keep their content and record their
 * topics and twist. Hard tiers that used only numbers, or used a letter only as a function name or to name the answer,
 * were rebuilt so that a constant must first be found from a stated fact; the original task then becomes the extra
 * final step, and the wrong answers come from mistakes in either step. Choices that mixed sentences and math now share
 * one format. Every `check` recomputes the answer from scratch.
 */
import type { RawQuestion } from '@/lib/types';
import { ints, near, r, roots, sameSet } from '../kit';

type Patch = Partial<RawQuestion> & { id: string };
const REVIEWED = '2026-12-03';
const teacher = (s: string) => ({ teacher: `AI teacher pass (Stellify): ${s}`, bias: 'AI bias and clarity pass (Stellify): neutral everyday or school context, no regional, cultural or income assumptions, plain wording with no double negatives.', date: REVIEWED });

export const NLEQ_STD: Patch[] = [
  // ---- medium: content kept, evidence recorded ----
  {
    id: 'm-nleq-01',
    meta: { mistakes: ['Flips the sign of the solution that comes from the factor x + 2.', 'Answers the opposite of the x coefficient, which is the sum of the solutions.', 'Answers the opposite of the constant term.', null], review: teacher('(x − 7)(x + 2) = x² − 5x − 14, so the positive solution is 7.') },
  },
  { id: 'm-nleq-02', meta: { review: teacher('2(11) + 3 = 25 and √25 = 5.') } },
  { id: 'm-c-nleq-01', meta: { review: teacher('(2x + 5)(x − 4) = 2x² − 3x − 20; the solutions are −2.5 and 4.') } },
  { id: 'm-nleq-n1', meta: { review: teacher('5(5 + 4) = 45.') } },
  { id: 'm-nleq-n8', meta: { review: teacher('12 × 14 = 168, and both are even.') } },
  { id: 'm-nleq-n15', meta: { review: teacher('144 − 16(3²) = 0.') } },
  {
    id: 'm-nleq-n16',
    why: [
      r`Two real solutions need a positive discriminant, but here $b^2 - 4ac = 16 - 40 = -24$.`,
      r`One real solution needs a discriminant of exactly 0, but here the discriminant is $-24$.`,
      r`Correct. The discriminant is $16 - 40 = -24$, which is negative, so there are no real solutions.`,
      r`A quadratic equation that is not true for every $x$ has at most two solutions.`,
    ],
    meta: { mistakes: ['Uses +40 instead of −40, a sign error in −4ac.', 'Treats a negative discriminant as zero.', null, 'Assumes the equation is true for every x.'], review: teacher('(−4)² − 4(2)(5) = −24 < 0.') },
  },
  { id: 'm-nleq-n22', meta: { review: teacher('x³ − 9x = x(x − 3)(x + 3), with zeros −3, 0 and 3.') } },
  {
    id: 'm-nleq-n28',
    why: [
      r`2 subtracts 1 from 3 without squaring; at $x = 2$, $\sqrt{2 - 1} = 1$, not 3.`,
      r`4 adds 1 to 3 without squaring; at $x = 4$, $\sqrt{4 - 1} = \sqrt{3}$, not 3.`,
      r`9 is $3^2$, the value of $x - 1$; adding 1 gives $x = 10$.`,
      r`Correct. $\sqrt{10 - 1} = \sqrt{9} = 3$.`,
    ],
    meta: { mistakes: ['Subtracts 1 from 3 instead of squaring and adding 1.', 'Adds 1 to 3 without squaring.', 'Squares 3 but forgets to add 1.', null], review: teacher('√(10 − 1) = 3.') },
  },
  { id: 'm-nleq-n29', meta: { review: teacher('4² = 16 = 4 + 12.') } },

  // ---- hard tiers: content kept, topics and twist recorded ----
  { id: 'm-nleq-03', meta: { concepts: ['the discriminant', 'solving for a constant'], twist: 'After setting the discriminant to 0, the student must include the leading coefficient 2 in 4ac.', review: teacher('64 − 8(8) = 0, and 2x² − 8x + 8 = 2(x − 2)².') } },
  { id: 'm-nleq-11', meta: { concepts: ['the discriminant', 'quadratic inequalities', 'greatest integer'], twist: 'After finding b² < 144, the student must exclude b = 12, where there is one solution.', review: teacher('11² − 144 < 0 and 12² − 144 = 0.') } },
  { id: 'm-nleq-12', meta: { concepts: ['intersections of a parabola and a line', 'the discriminant', 'solving for a constant'], twist: 'After combining the equations, the student must move −3 correctly before setting the discriminant to 0.', review: teacher('c = 13 gives x² − 8x + 16 = (x − 4)², one intersection.') } },
  {
    id: 'm-nleq-13',
    meta: { concepts: ['square roots of both sides', 'finding a constant from a solution', 'solving linear equations'], twist: 'After finding a = 2, the student must use the other square-root case to find the second solution.', mistakes: ['Flips the sign of the solution of 2x + 3 = 7.', 'Uses the absolute value of the rejected value of a.', null, 'Assumes the two solutions are opposites of each other.'], review: teacher('a = 2: (2(2) + 3)² = 49 and (2(−5) + 3)² = 49.') },
  },
  {
    id: 'm-nleq-14',
    meta: { concepts: ['sum and product of roots', 'solving for a constant'], twist: 'After finding the roots 3 and 6 from the sum, the student must multiply them to get c.', mistakes: ['Answers the smaller solution instead of c.', 'Answers the larger solution instead of c.', null, 'Multiplies the sum by the smaller solution instead of multiplying the two solutions.'], review: teacher('x² − 9x + 18 = (x − 3)(x − 6), and 6 = 2 · 3.') },
  },
  { id: 'm-nleq-17', meta: { concepts: ['systems of a parabola and a line', 'the discriminant', 'counting integers'], twist: 'After finding −2 < k < 6, the student must count integers and exclude both endpoints.', review: teacher('(2 − k)² − 16 < 0 holds for the integers −1 through 5.') } },
  {
    id: 'm-nleq-19',
    meta: { concepts: ['the quadratic formula', 'simplifying radicals', 'matching a form'], twist: 'After applying the formula, the student must reduce the fraction, which changes the radicand from 60 to 15.', mistakes: ['Uses the discriminant 60 without reducing to the denominator 2.', 'Halves 60 instead of dividing it by 4 under the radical.', null, 'Answers −b, the first term of the numerator.'], review: teacher('(3 ± √15)/2 are the roots of 2x² − 6x − 3.') },
  },
  {
    id: 'm-nleq-20',
    meta: { concepts: ['perfect square trinomials', 'solutions in terms of a constant', 'sums of squares'], twist: 'After writing the solutions as a ± 3, the student must square and add them, then take the positive root.', mistakes: [null, 'Forgets the +18 from the squared 3s, solving 2a² = 50.', 'Answers the sum of the solutions, 2a.', 'Answers a² instead of taking its square root.'], review: teacher('a = 4 gives solutions 7 and 1, and 49 + 1 = 50.') },
  },
  { id: 'm-x-nleq-01', meta: { concepts: ['sum and product of roots', 'eliminating a constant', 'factoring with integers'], twist: 'After eliminating k, the student must factor (r − 2)(s − 2) = 3 and use positivity to pick the pair.', review: teacher('k = 6 gives x² − 8x + 15 = (x − 3)(x − 5); a search over k from −100 to 100 finds no other.') } },
  { id: 'm-x-nleq-03', meta: { concepts: ['equations with absolute value', 'substitution', 'conditions on two positive roots'], twist: 'After substituting u = |x|, the student must require two distinct positive roots and count the integers.', review: teacher('a root search counts four solutions exactly for c = 1 to 8.') } },
  {
    id: 'm-c-nleq-02',
    meta: { concepts: ['sum and product of roots', 'sums of squares'], twist: 'After finding p + q and pq, the student must use (p + q)² − 2pq.', mistakes: ['Forgets to subtract 2pq from (p + q)².', null, 'Adds 2pq instead of subtracting it.', 'Subtracts pq once instead of 2pq.'], review: teacher('16 − 10/3 = 38/3, matching the roots found numerically.') },
  },
  {
    id: 'm-nleq-n2',
    meta: { concepts: ['the discriminant', 'testing values of a constant'], twist: 'After finding c > 9, the student must exclude the boundary value 9.', mistakes: ['Assumes a negative c makes the discriminant negative.', 'Reverses the inequality, picking a value less than 9.', 'Counts the boundary c = 9 as valid, but at it the discriminant is 0.', null], review: teacher('only c = 10 gives 36 − 4c < 0.') },
  },
  {
    id: 'm-nleq-n5',
    why: [
      r`Correct. $rs = -7.5$ and $k = -7$, so $rs + k = -14.5$.`,
      r`$-0.5$ uses $k = +7$; the sum of the roots is $-\frac{k}{2}$, so $k$ is negative.`,
      r`0.5 uses $rs = +7.5$ and $k = -7$; the product is $\frac{c}{a} = -\frac{15}{2}$.`,
      r`14.5 drops both negative signs: $rs$ is $-7.5$ and $k$ is $-7$.`,
    ],
    meta: { concepts: ['sum and product of roots', 'solving for a constant'], twist: 'After finding k from the sum, the student must find rs from the product and add the two.', mistakes: [null, 'Uses k = +7, forgetting the sign in −k/2.', 'Uses rs = +7.5, dropping the sign of c/a.', 'Drops both negative signs.'], review: teacher('k = −7: the roots of 2x² − 7x − 15 sum to 3.5 and multiply to −7.5.') },
  },
  { id: 'm-nleq-n11', meta: { concepts: ['factoring with integer roots', 'sum and product of roots', 'maximizing over factor pairs'], twist: 'After listing factor pairs of 12, the student must see that the most negative sum gives the greatest k.', review: teacher('k = −(r + s) over the integer pairs with rs = 12 is greatest, 13, at (−1, −12).') } },
  {
    id: 'm-nleq-n12',
    why: [
      r`$-1$ uses $3 - 4$, forgetting to square the 3; the point on the parabola is $(3, 3^2 - 4)$.`,
      r`Correct. The points $(\pm 3, 5)$ are on the parabola and 6 units apart.`,
      r`9 is $3^2$ without subtracting 4; on the parabola $y = x^2 - 4$, the height at $x = 3$ is 5.`,
      r`32 uses $x = 6$, the full distance, instead of half of it.`,
    ],
    meta: { concepts: ['symmetry of a parabola', 'distance between points', 'solving for a constant'], twist: 'After using symmetry to get x = ±3, the student must substitute back to find k.', mistakes: ['Forgets to square the 3, using 3 − 4.', null, 'Forgets to subtract 4 from 3².', 'Uses x = 6, the full distance, instead of half of it.'], review: teacher('x² − 4 = 5 has roots ±3, which are 6 apart.') },
  },
  { id: 'm-nleq-n18', meta: { concepts: ['the discriminant', 'solving for a constant', 'perfect squares'], twist: 'After finding b = 12, the student must solve the equation itself, not report b.', review: teacher('x² + 12x + 36 = (x + 6)².') } },
  {
    id: 'm-nleq-n19',
    meta: { concepts: ['systems of a parabola and a line', 'the discriminant', 'solving for a constant'], twist: 'After finding k = 7 or −1, the student must use the positive condition.', mistakes: ['Uses the absolute value of the negative root k = −1.', null, 'Answers k − 3 = 4 instead of k.', 'Assumes the x term must vanish, using k = 3.'], review: teacher('k = 7 gives x² + 4x + 4 = (x + 2)², one solution.') },
  },
  { id: 'm-nleq-n24', meta: { concepts: ['sum and product of roots', 'dividing by the leading coefficient'], twist: 'After finding rs and r + s, the student must divide by a = 2 before adding.', review: teacher('the roots 4 and 0.5 give 2 + 4.5 = 6.5.') } },
  {
    id: 'm-nleq-n25',
    meta: { concepts: ['the discriminant', 'quadratic inequalities in a constant'], twist: 'After finding k² > 36, the student must include both the positive and the negative values.', mistakes: [null, 'Reverses the inequality, giving the values with no real solutions.', 'Uses equality, the condition for exactly one solution.', 'Forgets the negative values of k.'], review: teacher('k = ±7 give positive discriminants; k = −5, 0, 5 give negative ones.') },
  },
  { id: 'm-nleq-n26', meta: { concepts: ['intersections of a parabola and a line', 'sums of squares'], twist: 'After finding the intersections, the student must square and add the x-coordinates.', review: teacher('the x-coordinates 1 and 2 give 1 + 4 = 5.') } },
  { id: 'm-nleq-n31', meta: { concepts: ['factoring a quadratic', 'matching factors', 'solving for a constant'], twist: 'After finding the solution −5, the student must convert it to the factor x + 5 and read k.', review: teacher('(x − 2)(x + 5) = x² + 3x − 10.') } },
  {
    id: 'm-nleq-n33',
    meta: { concepts: ['the discriminant', 'perfect squares', 'greatest integer'], twist: 'After finding b < 58, the student must exclude the boundary 58.', mistakes: ['Uses √841 instead of √(4 · 841).', null, 'Counts the boundary as valid, where the discriminant is 0.', 'Answers the bound on b² instead of on b.'], review: teacher('57² − 3,364 < 0 and 58² − 3,364 = 0.') },
  },
  { id: 'm-nleq-n34', meta: { concepts: ['the discriminant with a constant leading coefficient', 'solving for a constant'], twist: 'After setting the discriminant to 0, the student must divide by 4 · 16 = 64.', review: teacher('36x² − 48x + 16 = 4(3x − 2)².') } },
  { id: 'm-nleq-n37', meta: { concepts: ['x-intercepts as roots', 'sum and product of roots', 'distance between roots'], twist: 'After finding the roots 3 and 7 from the sum and the distance, the student must multiply them to get c.', review: teacher('x² − 10x + 21 has roots 3 and 7, which are 4 apart.') } },
  { id: 'm-nleq-n40', meta: { concepts: ['graphs above an axis', 'the discriminant', 'counting integers'], twist: 'After finding −8 < k < 8, the student must count integers, including 0.', review: teacher('k² − 64 < 0 holds for 15 integers.') } },
  {
    id: 'm-nleq-n43',
    why: [
      r`$-9$ has the sign wrong; it gives $x^2 - 2x - 17$, with two solutions.`,
      r`$-8$ gives $x^2 - 2x - 16 = 0$, whose discriminant $4 + 64$ is positive, so there are two solutions.`,
      r`8 gives $x^2 - 2x = 0$, with solutions 0 and 2.`,
      r`Correct. The equation becomes $(x - 1)^2 = 0$.`,
    ],
    meta: { concepts: ['expanding a product', 'the discriminant', 'the vertex of a parabola'], twist: 'After expanding, the student must set the discriminant of x² − 2x + (k − 8) to 0.', mistakes: ['Flips the sign of k, adding −9 instead of 9.', 'Uses the constant −8 of the product with its sign.', 'Makes the constant term zero instead of the discriminant.', null], review: teacher('k = 9 gives (x − 1)², which touches the axis once.') },
  },
  { id: 'm-nleq-n46', meta: { concepts: ['the discriminant', 'a quadratic in the constant', 'sum of possible values'], twist: 'After setting the discriminant to 0, the student must solve a quadratic in b and add its roots.', review: teacher('b = 2 and b = 6 both make the discriminant 0.') } },
  {
    id: 'm-nleq-n49',
    meta: { concepts: ['sum and product of roots', 'solving for a constant'], twist: 'After finding the roots 1 and 4, the student must multiply their product by a = 2 to get c.', mistakes: ['Answers rs = 4 instead of c = 2rs.', null, 'Uses the coefficient of x instead of c.', 'Multiplies rs by 4 instead of by the leading coefficient 2.'], review: teacher('2x² − 10x + 8 = 2(x − 1)(x − 4).') },
  },
  {
    id: 'm-nleq-n53',
    meta: { concepts: ['the discriminant', 'testing values of a constant'], twist: 'After finding k² > 64, the student must exclude the boundary 8.', mistakes: ['Assumes k = 0 leaves two solutions.', 'Reverses the inequality, choosing a value with k² < 64.', 'Counts the boundary as valid, where the discriminant is 0.', null], review: teacher('only k = 10 gives k² − 64 > 0.') },
  },

  // ---- hard tiers: rebuilt around a constant ----
  {
    id: 'm-nleq-04',
    stem: r`In the equation $\sqrt{x + k} = x - 2$, $k$ is a constant, and $x = 6$ is a solution. What is the solution set of the equation?`,
    choices: [r`$\{-1\}$`, r`$\{-1, 6\}$`, r`$\{2, 3\}$`, r`$\{6\}$`], answer: 3,
    steps: [
      r`**Find $k$.** At $x = 6$: $\sqrt{6 + k} = 4$, so $6 + k = 16$ and $k = 10$.`,
      r`**Square both sides.** $x + 10 = x^2 - 4x + 4$, so $x^2 - 5x - 6 = 0$ and $(x - 6)(x + 1) = 0$.`,
      r`**Check each candidate.** $x = 6$: $\sqrt{16} = 4 = 6 - 2$. ✓ $x = -1$: $\sqrt{9} = 3$, but $-1 - 2 = -3$, so $-1$ is extraneous.`,
      r`**Answer.** The solution set is $\{6\}$: choice D.`,
    ],
    why: [
      r`$\{-1\}$ rejects the wrong candidate: $x = 6$ is given as a solution, and $-1$ makes the right side $-3$.`,
      r`$\{-1, 6\}$ skips the check: $-1$ solves the squared equation, but $\sqrt{9} = 3$, not $-3$.`,
      r`$\{2, 3\}$ forgets to square 4 when finding $k$, using $6 + k = 4$, so $k = -2$; then 6 would not be a solution.`,
      r`Correct. With $k = 10$, only $x = 6$ satisfies the original equation.`,
    ],
    concept: 'Squaring both sides can create extraneous solutions, because it hides signs. Every candidate must be checked in the original equation.',
    strategy: 'Use x = 6 to find k, square both sides, solve the quadratic, then check each candidate.',
    trap: 'Keeping a candidate that makes the right side negative.',
    remember: 'A square root is never negative: any candidate with x − 2 < 0 must fail.',
    meta: { concepts: ['finding a constant from a solution', 'radical equations', 'extraneous solutions'], twist: 'After finding k = 10 and solving the squared equation, the student must check both candidates and reject −1.', mistakes: ['Swaps the check, rejecting 6 instead of the extraneous −1.', 'Skips the check and keeps the extraneous −1.', 'Forgets to square 4 when finding k, so k = −2.', null], review: teacher('k = 10; a root search of √(x + 10) − (x − 2) finds only 6; k = −2 gives {2, 3}.') },
    check: () => {
      const k = 4 ** 2 - 6; const f = (kk: number) => (x: number) => Math.sqrt(x + kk) - (x - 2);
      return k === 10 && sameSet(roots(f(k), -k, 100), [6]) && sameSet(roots(f(-2), 2, 100), [2, 3]) && near((-1) ** 2 - 5 * -1 - 6, 0);
    },
  },
  {
    id: 'm-nleq-05',
    stem: r`$$\frac{x}{x - 3} - \frac{k}{x} = \frac{9}{x(x - 3)}$$ In the given equation, $k$ is a positive constant. For some values of $k$, the equation has no solution. What is the sum of all such values of $k$?`,
    answer: ['9'],
    steps: [
      r`**Clear the denominators.** Multiply every term by $x(x - 3)$: $x^2 - k(x - 3) = 9$, so $x^2 - kx + 3k - 9 = 0$.`,
      r`**Factor.** $x^2 - kx + 3k - 9 = (x - 3)(x - (k - 3))$, so the candidates are $x = 3$ and $x = k - 3$.`,
      r`**Apply the restrictions.** $x = 3$ and $x = 0$ make a denominator zero. So $x = 3$ is always rejected, and $x = k - 3$ is a solution unless $k - 3 = 3$ or $k - 3 = 0$.`,
      r`**Answer.** The equation has no solution when $k = 6$ or $k = 3$, and $6 + 3 = 9$.`,
    ],
    why: [
      r`6: this finds only $k = 6$, where the candidate is $x = 3$; at $k = 3$ the candidate is $x = 0$, which makes $\frac{k}{x}$ undefined.`,
      r`3: this finds only $k = 3$; at $k = 6$ both candidates are $x = 3$, which makes $x - 3$ zero.`,
      r`18: this multiplies the two values instead of adding them.`,
    ],
    concept: 'Clearing denominators can produce candidates that make a denominator zero. Those candidates are extraneous and must be rejected.',
    strategy: 'Clear the denominators, factor to get candidates 3 and k − 3, then find each k that sends k − 3 to a forbidden value.',
    trap: 'Forgetting that x = 0 is also forbidden, because of the term k/x.',
    remember: 'List every value that makes any denominator zero before solving.',
    meta: { concepts: ['rational equations', 'extraneous solutions', 'factoring with a constant', 'domain restrictions'], twist: 'After factoring, the student must check both forbidden values, 3 and 0, and add the two values of k.', review: teacher('a root search over k from 0.5 to 12 finds no solution only at k = 3 and k = 6; k = 4 gives x = 1 and k = 2 gives x = −1.') },
    check: () => {
      const sols = (k: number) => roots((x) => x * x - k * x + 3 * k - 9, -30, 30).filter((x) => Math.abs(x) > 1e-6 && Math.abs(x - 3) > 1e-6);
      const none = ints(1, 24).map((i) => i / 2).filter((k) => sols(k).length === 0);
      return sameSet(none, [3, 6]) && sameSet(sols(4), [1]) && sameSet(sols(2), [-1]);
    },
  },
  {
    id: 'm-nleq-06',
    stem: r`In the equation $4^{x + 1} = 8^{x - k}$, $k$ is a constant, and the solution is $x = 5$. What is the solution to the equation $4^{x + 1} = 8^{x + k}$?`,
    answer: ['-1'],
    steps: [
      r`**Use base 2.** $4^{x + 1} = 2^{2x + 2}$ and $8^{x - k} = 2^{3x - 3k}$, so the exponents are equal: $2x + 2 = 3x - 3k$.`,
      r`**Find $k$.** At $x = 5$: $12 = 15 - 3k$, so $k = 1$.`,
      r`**Solve the second equation.** $4^{x + 1} = 8^{x + 1}$ gives $2x + 2 = 3x + 3$, so $x = -1$.`,
      r`**Check.** $4^0 = 1$ and $8^0 = 1$. ✓`,
    ],
    why: [
      r`5: this is the solution of the first equation; the second equation has $x + k$ in the exponent, not $x - k$.`,
      r`1: this is the value of $k$, found in the first step, not the solution of the second equation.`,
      r`$-\frac{1}{2}$: this writes $4^{x + 1}$ as $2^{x + 2}$, forgetting to double $x$; then $x + 2 = 3x + 3$ gives $-\frac{1}{2}$.`,
    ],
    concept: 'Write both sides as powers of the same base; then the exponents must be equal.',
    strategy: 'Rewrite with base 2, use x = 5 to find k, then solve the new exponent equation.',
    trap: 'Not distributing the 2 and the 3 over the whole exponent.',
    remember: '8^(x + 1) = 2^(3x + 3): the 3 multiplies every term.',
    meta: { concepts: ['exponential equations with a common base', 'finding a constant from a solution', 'linear equations'], twist: 'After finding k = 1, the student must solve a second exponential equation with x + k in the exponent.', review: teacher('k = 1: 4⁶ = 8⁴ = 4096 and 4⁰ = 8⁰ = 1.') },
    check: () => {
      const k = (15 - 12) / 3;
      return k === 1 && near(4 ** 6, 8 ** (5 - k)) && sameSet(roots((x) => (x + 1) * Math.log(4) - (x + k) * Math.log(8), -20, 20), [-1]);
    },
  },
  {
    id: 'm-nleq-07',
    stem: r`In the equation $3x^2 + bx + 7 = 0$, $b$ is a constant, and $x = 1$ is a solution. What is the sum of the solutions to the equation?`,
    choices: [r`$-\dfrac{10}{3}$`, r`$\dfrac{7}{3}$`, r`$10$`, r`$\dfrac{10}{3}$`], answer: 3,
    steps: [
      r`**Find $b$.** At $x = 1$: $3 + b + 7 = 0$, so $b = -10$.`,
      r`**Use the sum of the roots.** For $ax^2 + bx + c = 0$, the solutions add to $-\dfrac{b}{a} = -\dfrac{-10}{3} = \dfrac{10}{3}$.`,
      r`**Check.** The product is $\dfrac{c}{a} = \dfrac{7}{3}$, so with one root 1 the other is $\dfrac{7}{3}$, and $1 + \dfrac{7}{3} = \dfrac{10}{3}$. ✓`,
      r`**Answer.** Choice D.`,
    ],
    why: [
      r`$-\frac{10}{3}$ uses $\frac{b}{a}$ and forgets the negative sign in the formula $-\frac{b}{a}$.`,
      r`$\frac{7}{3}$ is the other solution, and also $\frac{c}{a}$, the product of the solutions, not their sum.`,
      r`10 is $-b$ without dividing by the leading coefficient $a = 3$.`,
      r`Correct. With $b = -10$, the solutions 1 and $\frac{7}{3}$ add to $\frac{10}{3}$.`,
    ],
    concept: 'For ax² + bx + c = 0, the solutions add to −b/a and multiply to c/a.',
    strategy: 'Substitute x = 1 to find b, then use −b/a.',
    trap: 'Forgetting the minus sign or the division by a.',
    remember: 'Sum = −b/a; product = c/a.',
    meta: { concepts: ['finding a constant from a solution', 'sum and product of roots'], twist: 'After finding b = −10, the student must apply −b/a, dividing by 3.', mistakes: ['Uses b/a and forgets the negative sign.', 'Answers the other solution, which is the product c/a.', 'Forgets to divide −b by the leading coefficient 3.', null], review: teacher('b = −10; the roots of 3x² − 10x + 7 are 1 and 7/3.') },
    check: () => {
      const b = -(3 + 7); const s = roots((x) => 3 * x * x + b * x + 7, -20, 20);
      return b === -10 && sameSet(s, [1, 7 / 3]) && near(s[0] + s[1], 10 / 3);
    },
  },
  {
    id: 'm-nleq-08',
    stem: r`$$y = x^2 - 4x + 3$$ $$y = x + k$$ In the given system of equations, $k$ is a constant. The graph of the second equation in the $xy$-plane passes through the point $(1, 0)$. What is the greater of the two $y$-coordinates of the points where the graphs intersect?`,
    answer: ['3'],
    steps: [
      r`**Find $k$.** $0 = 1 + k$, so $k = -1$ and the line is $y = x - 1$.`,
      r`**Set the expressions equal.** $x^2 - 4x + 3 = x - 1$, so $x^2 - 5x + 4 = 0$ and $(x - 1)(x - 4) = 0$.`,
      r`**Find the $y$-coordinates.** $x = 1$ gives $y = 0$, and $x = 4$ gives $y = 3$.`,
      r`**Answer.** The greater $y$-coordinate is 3.`,
    ],
    why: [
      r`4: this is the greater $x$-coordinate, not the greater $y$-coordinate.`,
      r`0: this is the smaller $y$-coordinate, at the given point $(1, 0)$.`,
      r`5: this uses $k = 1$, a sign slip; the line through $(1, 0)$ is $y = x - 1$.`,
    ],
    strategy: 'Find k from the point on the line, then set the expressions for y equal and solve.',
    meta: { concepts: ['finding a constant from a point', 'systems of a parabola and a line', 'factoring a quadratic'], twist: 'After solving for the x-coordinates, the student must find and compare the y-coordinates.', review: teacher('k = −1; the intersections are (1, 0) and (4, 3).') },
    check: () => {
      const k = 0 - 1; const xs = roots((x) => x * x - 4 * x + 3 - (x + k), -20, 20);
      return k === -1 && sameSet(xs, [1, 4]) && Math.max(...xs.map((x) => x + k)) === 3;
    },
  },
  {
    id: 'm-nleq-09',
    stem: r`In the equation $|x^2 - 5| = k$, $k$ is a constant, and $x = 3$ is a solution. What is the sum of the squares of all the distinct real solutions to the equation?`,
    choices: [r`$4$`, r`$10$`, r`$18$`, r`$20$`], answer: 3,
    steps: [
      r`**Find $k$.** $|9 - 5| = 4$, so $k = 4$.`,
      r`**Split into two cases.** $x^2 - 5 = 4$ gives $x^2 = 9$, so $x = \pm 3$. $x^2 - 5 = -4$ gives $x^2 = 1$, so $x = \pm 1$.`,
      r`**Square and add.** $9 + 9 + 1 + 1 = 20$.`,
      r`**Answer.** Choice D.`,
    ],
    why: [
      r`4 is the value of $k$, found in the first step, not the sum of the squares of the solutions.`,
      r`10 counts only the positive solutions, 3 and 1; each case also has a negative solution.`,
      r`18 solves only the case $x^2 - 5 = 4$, getting $\pm 3$; the case $x^2 - 5 = -4$ gives $\pm 1$ as well.`,
      r`Correct. The solutions are $-3, -1, 1, 3$, and their squares add to 20.`,
    ],
    concept: '|A| = k with k > 0 splits into A = k or A = −k; each case can give its own solutions.',
    strategy: 'Use x = 3 to find k, split into two cases, solve each, then square and add.',
    trap: 'Solving only one case, or keeping only positive solutions.',
    remember: '|A| = k means A = k or A = −k.',
    meta: { concepts: ['finding a constant from a solution', 'absolute value equations', 'solving x² = c'], twist: 'After finding k = 4 and both cases, the student must square and add all four solutions.', mistakes: ['Answers k = 4 instead of the sum of squares.', 'Counts only the positive solutions.', 'Solves only the case x² − 5 = k.', null], review: teacher('k = 4; a root search finds −3, −1, 1, 3, and their squares add to 20.') },
    check: () => {
      const k = Math.abs(9 - 5); const s = roots((x) => Math.abs(x * x - 5) - k, -10, 10);
      return k === 4 && sameSet(s, [-3, -1, 1, 3]) && near(s.reduce((t, x) => t + x * x, 0), 20);
    },
  },
  {
    id: 'm-nleq-10',
    stem: r`The length of a rectangular garden is $k$ meters more than twice its width, where $k$ is a constant. A garden of this shape with a width of 5 meters would have an area of 70 square meters. If the actual garden has an area of 96 square meters, what is its width, in meters?`,
    answer: ['6'],
    steps: [
      r`**Find $k$.** With width 5, the length is $10 + k$, so $5(10 + k) = 70$ and $k = 4$.`,
      r`**Write the area equation.** With width $w$, the length is $2w + 4$: $w(2w + 4) = 96$, so $w^2 + 2w - 48 = 0$.`,
      r`**Factor.** $(w + 8)(w - 6) = 0$, so $w = -8$ or $w = 6$.`,
      r`**Answer.** A width cannot be negative, so $w = 6$. Check: $6 \times 16 = 96$. ✓`,
    ],
    why: [
      r`16: this is the length ($2 \cdot 6 + 4$), not the width.`,
      r`8: this is the rejected root $-8$ with its sign dropped; $8(20) = 160$, not 96.`,
      r`4: this is the value of $k$, the extra length, not the width.`,
    ],
    strategy: 'Use the 5-meter garden to find k, then write w(2w + k) = 96 and keep the positive root.',
    meta: { concepts: ['finding a constant from a linear equation', 'area models', 'solving a quadratic', 'rejecting a negative root'], twist: 'After finding k = 4 and solving the quadratic, the student must reject the negative root.', review: teacher('5(10 + 4) = 70 and 6(2 · 6 + 4) = 96.') },
    check: () => {
      const k = 70 / 5 - 10;
      return k === 4 && sameSet(roots((w) => w * (2 * w + k) - 96, 0.001, 100), [6]) && near(8 * (16 + k), 160);
    },
  },
  {
    id: 'm-nleq-15',
    stem: r`In the equation $x - k\sqrt{x} + 10 = 0$, $k$ is a constant, and $x = 4$ is a solution. What is the sum of the solutions to the equation?`,
    answer: ['29'],
    steps: [
      r`**Find $k$.** At $x = 4$: $4 - 2k + 10 = 0$, so $k = 7$.`,
      r`**Substitute $u = \sqrt{x}$.** Then $x = u^2$, and the equation is $u^2 - 7u + 10 = 0$, so $(u - 2)(u - 5) = 0$.`,
      r`**Return to $x$.** $\sqrt{x} = 2$ gives $x = 4$, and $\sqrt{x} = 5$ gives $x = 25$. Both check: $25 - 35 + 10 = 0$.`,
      r`**Answer.** $4 + 25 = 29$.`,
    ],
    why: [
      r`7: this is the sum of the values of $\sqrt{x}$ (2 and 5), which is also $k$, not the sum of the values of $x$.`,
      r`10: this is the product of the values of $\sqrt{x}$, read from the constant term.`,
      r`25: this is only the new solution; the given solution 4 must be added.`,
    ],
    strategy: 'Use x = 4 to find k, then treat the equation as a quadratic in √x.',
    meta: { concepts: ['finding a constant from a solution', 'substitution u = √x', 'factoring a quadratic'], twist: 'After finding k = 7, the student must solve for √x and then square to get x.', review: teacher('k = 7; a root search finds 4 and 25.') },
    check: () => {
      const k = (4 + 10) / 2; const s = roots((x) => x - k * Math.sqrt(x) + 10, 0, 200);
      return k === 7 && sameSet(s, [4, 25]) && near(s[0] + s[1], 29);
    },
  },
  {
    id: 'm-nleq-16',
    stem: r`In the equation $3^{x^2 - 4x} = \dfrac{1}{k}$, $k$ is a positive constant, and $x = 1$ is a solution. What is the product of the solutions to the equation?`,
    answer: ['3'],
    steps: [
      r`**Find $k$.** At $x = 1$: $3^{-3} = \dfrac{1}{27} = \dfrac{1}{k}$, so $k = 27$.`,
      r`**Equal bases mean equal exponents.** $3^{x^2 - 4x} = 3^{-3}$, so $x^2 - 4x = -3$.`,
      r`**Factor.** $x^2 - 4x + 3 = 0$, so $(x - 1)(x - 3) = 0$ and $x = 1$ or $x = 3$.`,
      r`**Answer.** The product is $1 \cdot 3 = 3$.`,
    ],
    why: [
      r`4: this is the sum of the solutions ($1 + 3$), not the product.`,
      r`$-3$: this uses $x^2 - 4x - 3 = 0$, a sign error when moving $-3$ to the left side.`,
      r`27: this is the value of $k$, not the product of the solutions.`,
    ],
    strategy: 'Use x = 1 to find k, write 1/k as a power of 3, set the exponents equal, and solve.',
    meta: { concepts: ['finding a constant from a solution', 'exponential equations', 'product of roots'], twist: 'After finding k = 27, the student must write 1/27 as 3⁻³ and solve the quadratic in the exponent.', review: teacher('k = 27; the solutions of x² − 4x = −3 are 1 and 3.') },
    check: () => {
      const k = 3 ** 3; const s = roots((x) => (x * x - 4 * x) * Math.log(3) + Math.log(k), -10, 10);
      return k === 27 && sameSet(s, [1, 3]) && near(s[0] * s[1], 3);
    },
  },
  {
    id: 'm-nleq-18',
    stem: r`Working alone, pump A can fill a tank in $x$ hours, and pump B can fill the same tank in $x + k$ hours, where $k$ is a constant. Working together, the two pumps fill the tank in 6 hours. If pump B alone takes 15 hours, what is the value of $k$?`,
    answer: ['5'],
    steps: [
      r`**Add the rates.** Together they fill $\dfrac{1}{6}$ of the tank per hour, and pump B fills $\dfrac{1}{15}$: $\dfrac{1}{x} + \dfrac{1}{15} = \dfrac{1}{6}$.`,
      r`**Solve for pump A's rate.** $\dfrac{1}{x} = \dfrac{1}{6} - \dfrac{1}{15} = \dfrac{5 - 2}{30} = \dfrac{1}{10}$, so $x = 10$.`,
      r`**Find $k$.** $x + k = 15$, so $k = 15 - 10 = 5$.`,
      r`**Check.** $\dfrac{1}{10} + \dfrac{1}{15} = \dfrac{3 + 2}{30} = \dfrac{1}{6}$. ✓`,
    ],
    why: [
      r`10: this is pump A's time, $x$, not the difference $k$ between the two times.`,
      r`9: this subtracts the times, $15 - 6$; times do not add or subtract, rates do.`,
      r`15: this is pump B's time, $x + k$, not $k$.`,
    ],
    concept: 'Work rates add: if a job takes t hours, the rate is 1/t of the job per hour.',
    strategy: 'Subtract pump B\'s rate from the combined rate to get pump A\'s rate, then find x and k.',
    trap: 'Adding or subtracting times instead of rates.',
    remember: 'Rates add; times do not.',
    meta: { concepts: ['work-rate equations', 'rational equations', 'solving for a constant'], twist: 'After finding pump A\'s time x = 10 from the rates, the student must compute k = 15 − x.', review: teacher('1/10 + 1/15 = 1/6, and 15 − 10 = 5.') },
    check: () => {
      const x = 1 / (1 / 6 - 1 / 15); const k = 15 - x;
      return near(x, 10) && near(k, 5) && sameSet(roots((t) => 1 / t + 1 / (t + k) - 1 / 6, 0.01, 200), [10]);
    },
  },
  {
    id: 'm-x-nleq-02',
    stem: r`For a value of $x$, $\sqrt{x + 5} + \sqrt{x - 3} = k$ and $\sqrt{x + 5} - \sqrt{x - 3} = 1$, where $k$ is a constant. What is the value of $x$?`,
    answer: ['61/4', '15.25'],
    steps: [
      r`**Multiply the two equations.** $\left(\sqrt{x + 5} + \sqrt{x - 3}\right)\left(\sqrt{x + 5} - \sqrt{x - 3}\right) = (x + 5) - (x - 3) = 8$, so $k \cdot 1 = 8$ and $k = 8$.`,
      r`**Add the two equations.** $2\sqrt{x + 5} = 8 + 1 = 9$, so $\sqrt{x + 5} = \dfrac{9}{2}$.`,
      r`**Square.** $x + 5 = \dfrac{81}{4}$, so $x = \dfrac{81}{4} - \dfrac{20}{4} = \dfrac{61}{4}$.`,
      r`**Check.** $\sqrt{x - 3} = \sqrt{\dfrac{49}{4}} = \dfrac{7}{2}$, and $\dfrac{9}{2} - \dfrac{7}{2} = 1$. ✓`,
    ],
    why: [
      r`8: this is the value of $k$, found from the product of the two equations, not $x$.`,
      r`$\frac{81}{4}$: this is $x + 5$; subtract 5 to get $x$.`,
      r`$\frac{9}{2}$: this is $\sqrt{x + 5}$, which must still be squared before subtracting 5.`,
    ],
    concept: 'A sum and a difference of the same two square roots multiply to the difference of their squares, which removes the roots.',
    strategy: 'Multiply the equations to find k, add them to isolate √(x + 5), then square.',
    trap: 'Stopping at k, at √(x + 5) or at x + 5.',
    remember: '(√A + √B)(√A − √B) = A − B.',
    meta: { concepts: ['radical equations', 'the product of conjugates', 'systems of equations'], twist: 'After finding k = 8 from the product, the student must add the equations and square to find x.', review: teacher('x = 15.25: √20.25 = 4.5 and √12.25 = 3.5, so the sum is 8 and the difference is 1.') },
    check: () => {
      const x = 61 / 4; const a = Math.sqrt(x + 5), b = Math.sqrt(x - 3);
      return near(a - b, 1) && near(a + b, 8) && sameSet(roots((t) => Math.sqrt(t + 5) - Math.sqrt(t - 3) - 1, 3, 200), [61 / 4]);
    },
  },
  {
    id: 'm-x-nleq-04',
    stem: r`If $x^2 + y^2 = k$, $xy = 12$ and $x - y = 1$, where $k$ is a constant and $x > y > 0$, what is the value of $x^3 - y^3$?`,
    answer: ['37'],
    steps: [
      r`**Find $k$.** $(x - y)^2 = x^2 + y^2 - 2xy$, so $1 = k - 24$ and $k = 25$.`,
      r`**Factor the difference of cubes.** $x^3 - y^3 = (x - y)(x^2 + xy + y^2)$.`,
      r`**Substitute.** $x^2 + xy + y^2 = 25 + 12 = 37$, and $x - y = 1$.`,
      r`**Answer.** $x^3 - y^3 = 1 \cdot 37 = 37$. Check with $x = 4$, $y = 3$: $64 - 27 = 37$. ✓`,
    ],
    why: [
      r`91: this is $x^3 + y^3$ ($64 + 27$); the question asks for the difference.`,
      r`13: this uses $x^2 - xy + y^2 = 25 - 12$, the factor that belongs to the sum of cubes.`,
      r`25: this is the value of $k$, the sum of the squares, not the difference of the cubes.`,
    ],
    strategy: 'Find k from (x − y)², then use x³ − y³ = (x − y)(x² + xy + y²).',
    meta: { concepts: ['the square of a difference', 'the difference of cubes', 'solving for a constant'], twist: 'After finding k = 25, the student must factor the difference of cubes and substitute.', review: teacher('x = 4 and y = 3: 16 + 9 = 25, 4 · 3 = 12, 4 − 3 = 1 and 64 − 27 = 37.') },
    check: () => {
      const k = 1 + 2 * 12; const x = 4, y = 3;
      return k === 25 && x * x + y * y === k && x * y === 12 && x - y === 1 && x ** 3 - y ** 3 === 37 && 1 * (k + 12) === 37;
    },
  },
  {
    id: 'm-x-nleq-05',
    stem: r`In the equation $9^x - k \cdot 3^{x + 1} + 27 = 0$, $k$ is a constant, and $x = 1$ is a solution. What is the product of the solutions to the equation?`,
    answer: ['2'],
    steps: [
      r`**Find $k$.** At $x = 1$: $9 - 9k + 27 = 0$, so $k = 4$.`,
      r`**Substitute $u = 3^x$.** Then $9^x = u^2$ and $3^{x + 1} = 3u$, so $u^2 - 12u + 27 = 0$ and $(u - 3)(u - 9) = 0$.`,
      r`**Return to $x$.** $3^x = 3$ gives $x = 1$, and $3^x = 9$ gives $x = 2$.`,
      r`**Answer.** The product is $1 \cdot 2 = 2$.`,
    ],
    why: [
      r`27: this is the product of the values of $u = 3^x$ (3 and 9), not of the values of $x$.`,
      r`3: this is the sum of the solutions ($1 + 2$), not the product.`,
      r`4: this is the value of $k$, found in the first step, not a product of solutions.`,
    ],
    strategy: 'Use x = 1 to find k, then substitute u = 3^x to get a quadratic in u.',
    meta: { concepts: ['finding a constant from a solution', 'exponential equations', 'substitution u = 3^x'], twist: 'After finding k = 4 and solving for u, the student must convert back to x before multiplying.', review: teacher('k = 4; a root search finds x = 1 and x = 2.') },
    check: () => {
      const k = (9 + 27) / 9; const s = roots((x) => 9 ** x - k * 3 ** (x + 1) + 27, -5, 6);
      return k === 4 && sameSet(s, [1, 2]) && near(s[0] * s[1], 2);
    },
  },
  {
    id: 'm-nleq-n3',
    stem: r`If $2^{3x - 1} = 32$ and $2^{x + k} = \dfrac{1}{2}$, where $k$ is a constant, what is the value of $k$?`,
    answer: ['-3'],
    steps: [
      r`**Solve the first equation.** $32 = 2^5$, so $3x - 1 = 5$ and $x = 2$.`,
      r`**Rewrite the second equation.** $\dfrac{1}{2} = 2^{-1}$, so $x + k = -1$.`,
      r`**Solve for $k$.** $2 + k = -1$, so $k = -3$.`,
      r`**Check.** $2^{2 - 3} = 2^{-1} = \dfrac{1}{2}$. ✓`,
    ],
    why: [
      r`2: this is the value of $x$, found from the first equation, not $k$.`,
      r`$-1$: this is the value of the exponent $x + k$, not $k$ itself.`,
      r`3: this flips the sign of $k$; with $k = 3$, $2^{2 + 3} = 32$, not $\frac{1}{2}$.`,
    ],
    strategy: 'Solve the first equation for x, write 1/2 as a power of 2, then solve for k.',
    meta: { concepts: ['exponential equations with a common base', 'negative exponents', 'solving for a constant'], twist: 'After finding x = 2, the student must write 1/2 as 2⁻¹ and solve for k.', review: teacher('x = 2 gives 2⁵ = 32, and 2^(2 − 3) = 1/2.') },
    check: () => {
      const x = (5 + 1) / 3; const k = -1 - x;
      return x === 2 && k === -3 && near(2 ** (3 * x - 1), 32) && near(2 ** (x + k), 0.5);
    },
  },
  {
    id: 'm-nleq-n4',
    stem: r`The equation $\dfrac{3}{x - 2} = \dfrac{k}{x + 2}$, where $k$ is a constant, has the solution $x = 8$. What is the solution to the equation $\dfrac{3}{x - 2} = \dfrac{k}{x - 4}$?`,
    choices: [r`$-1$`, r`$1$`, r`$5$`, r`$7$`], answer: 0,
    steps: [
      r`**Find $k$.** At $x = 8$: $\dfrac{3}{6} = \dfrac{k}{10}$, so $k = 5$.`,
      r`**Cross-multiply the new equation.** $3(x - 4) = 5(x - 2)$, so $3x - 12 = 5x - 10$.`,
      r`**Solve.** $-2 = 2x$, so $x = -1$.`,
      r`**Check.** $\dfrac{3}{-3} = -1$ and $\dfrac{5}{-5} = -1$. ✓ Choice A.`,
    ],
    why: [
      r`Correct. With $k = 5$, both sides equal $-1$ when $x = -1$.`,
      r`1 makes a sign slip at the end, solving $-2x = 2$ as $x = 1$; at $x = 1$ the sides are $-3$ and $-\frac{5}{3}$.`,
      r`5 is the value of $k$, found from the first equation, not the solution of the second equation.`,
      r`7 cross-multiplies with the denominators swapped, $3(x - 2) = 5(x - 4)$.`,
    ],
    concept: 'Cross-multiplying a proportion is allowed when no denominator is zero; check the answer in the original.',
    strategy: 'Use x = 8 to find k, then cross-multiply the new proportion and solve.',
    trap: 'Pairing each numerator with its own denominator when cross-multiplying.',
    remember: 'a/b = c/d → ad = bc.',
    meta: { concepts: ['finding a constant from a solution', 'rational equations', 'cross-multiplication'], twist: 'After finding k = 5, the student must solve a second proportion with a new denominator.', mistakes: [null, 'Makes a sign slip at the end, solving −2x = 2 as x = 1.', 'Answers k = 5 instead of the solution.', 'Swaps the denominators when cross-multiplying.'], review: teacher('k = 5; 3/(x − 2) = 5/(x − 4) has the single root −1; 3(x − 2) = 5(x − 4) gives 7.') },
    check: () => {
      const k = (3 / 6) * 10;
      return k === 5 && sameSet(roots((x) => 3 * (x - 4) - k * (x - 2), -20, 20), [-1]) && sameSet(roots((x) => 3 * (x - 2) - k * (x - 4), -20, 20), [7]);
    },
  },
  {
    id: 'm-nleq-n6',
    stem: r`The parabola $y = x^2 - 2x - 3$ and the line $y = -x + k$, where $k$ is a constant, meet at two points. The line passes through the point $(3, 0)$. What is the sum of the $x$-coordinates of the two points where the graphs meet?`,
    answer: ['1'],
    steps: [
      r`**Find $k$.** $0 = -3 + k$, so $k = 3$.`,
      r`**Set the $y$-values equal.** $x^2 - 2x - 3 = -x + 3$, so $x^2 - x - 6 = 0$.`,
      r`**Solve.** $(x - 3)(x + 2) = 0$, so $x = 3$ or $x = -2$.`,
      r`**Add.** $3 + (-2) = 1$. (Shortcut: the sum of the roots of $x^2 - x - 6$ is $-(-1) = 1$.)`,
    ],
    why: [
      r`$-1$: this reverses the sign of the sum; for $x^2 - x - 6 = 0$ the roots add to $+1$.`,
      r`$-6$: this is the product of the $x$-coordinates, not their sum.`,
      r`3: this is only the given point's $x$-coordinate; the other point, at $x = -2$, must be added.`,
    ],
    strategy: 'Use (3, 0) to find k, set the y-values equal, and add the roots.',
    meta: { concepts: ['finding a constant from a point', 'systems of a parabola and a line', 'sum of roots'], twist: 'After finding k = 3, the student must form the quadratic and add its roots.', review: teacher('k = 3; the intersections are at x = 3 and x = −2.') },
    check: () => {
      const k = 3; const xs = roots((x) => x * x - 2 * x - 3 - (-x + k), -20, 20);
      return 0 === -3 + k && sameSet(xs, [-2, 3]) && near(xs[0] + xs[1], 1);
    },
  },
  {
    id: 'm-nleq-n7',
    stem: r`In the equation $\sqrt{3x + k} = x - 2$, $k$ is a constant, and $x = 7$ is a solution. How many real solutions does the equation have?`,
    choices: ['Exactly one', 'Exactly two', 'None', 'Infinitely many'], answer: 0,
    steps: [
      r`**Find $k$.** At $x = 7$: $\sqrt{21 + k} = 5$, so $21 + k = 25$ and $k = 4$.`,
      r`**Square both sides.** $3x + 4 = x^2 - 4x + 4$, so $x^2 - 7x = 0$ and $x = 0$ or $x = 7$.`,
      r`**Check each candidate.** $x = 0$: $\sqrt{4} = 2$, but $0 - 2 = -2$, so 0 is extraneous. $x = 7$: $\sqrt{25} = 5 = 7 - 2$. ✓`,
      r`**Answer.** Exactly one real solution: choice A.`,
    ],
    why: [
      r`Correct. With $k = 4$, only $x = 7$ satisfies the original equation; $x = 0$ is extraneous.`,
      r`$x = 0$ solves the squared equation but not the original: a square root cannot equal $-2$.`,
      r`$x = 7$ is given as a solution, and it does work: $\sqrt{25} = 5 = 7 - 2$.`,
      r`Squaring gives a quadratic, which has at most two solutions, so there cannot be infinitely many.`,
    ],
    meta: { concepts: ['finding a constant from a solution', 'radical equations', 'extraneous solutions'], twist: 'After finding k = 4 and squaring, the student must check both candidates and reject x = 0.', mistakes: [null, 'Skips the check and keeps the extraneous x = 0.', 'Ignores the given solution x = 7.', 'Assumes squaring makes the equation true for every x.'], review: teacher('k = 4; a root search of √(3x + 4) − (x − 2) finds only 7.') },
    check: () => {
      const k = 25 - 21;
      return k === 4 && sameSet(roots((x) => Math.sqrt(3 * x + k) - (x - 2), -4 / 3, 50), [7]) && sameSet(roots((x) => x * x - 7 * x, -10, 20), [0, 7]);
    },
  },
  {
    id: 'm-nleq-n9',
    stem: r`In the equation $x^4 - kx^2 + 4 = 0$, $k$ is a constant, and $x = 1$ is a solution. What is the set of all real solutions to the equation?`,
    choices: [r`$\{1, 4\}$`, r`$\{1, 2\}$`, r`$\{-4, -1, 1, 4\}$`, r`$\{-2, -1, 1, 2\}$`], answer: 3,
    steps: [
      r`**Find $k$.** At $x = 1$: $1 - k + 4 = 0$, so $k = 5$.`,
      r`**See the hidden quadratic.** With $u = x^2$: $u^2 - 5u + 4 = 0$, so $(u - 1)(u - 4) = 0$.`,
      r`**Return to $x$.** $x^2 = 1$ gives $x = \pm 1$; $x^2 = 4$ gives $x = \pm 2$.`,
      r`**Answer.** $\{-2, -1, 1, 2\}$: choice D.`,
    ],
    why: [
      r`$\{1, 4\}$ are the values of $u = x^2$, not of $x$; each must be square-rooted.`,
      r`This leaves out the negative solutions; $x^2 = 1$ and $x^2 = 4$ each have two solutions.`,
      r`This takes $\pm$ of the values of $x^2$ instead of their square roots.`,
      r`Correct. With $k = 5$, each value of $x^2$ gives a positive and a negative solution.`,
    ],
    strategy: 'Use x = 1 to find k, then solve the quadratic in u = x² and take ± square roots.',
    meta: { concepts: ['finding a constant from a solution', 'equations quadratic in x²', 'square roots with ±'], twist: 'After finding k = 5 and solving for x², the student must take both square roots of each value.', mistakes: ['Stops at the values of x² instead of x.', 'Forgets the negative solutions.', 'Takes ± of the values of x² instead of their square roots.', null], review: teacher('k = 5; a root search of x⁴ − 5x² + 4 finds −2, −1, 1, 2.') },
    check: () => {
      const k = 1 + 4;
      return k === 5 && sameSet(roots((x) => x ** 4 - k * x * x + 4, -10, 10), [-2, -1, 1, 2]);
    },
  },
  {
    id: 'm-nleq-n10',
    stem: r`In the equation $\dfrac{6}{x} + \dfrac{6}{x + k} = 3$, $k$ is a constant, and $x = -2$ is a solution. What is the positive solution to the equation?`,
    answer: ['3'],
    steps: [
      r`**Find $k$.** At $x = -2$: $-3 + \dfrac{6}{k - 2} = 3$, so $\dfrac{6}{k - 2} = 6$ and $k = 3$.`,
      r`**Clear the denominators.** Multiply by $x(x + 3)$: $6(x + 3) + 6x = 3x(x + 3)$, so $3x^2 - 3x - 18 = 0$, or $x^2 - x - 6 = 0$.`,
      r`**Factor.** $(x - 3)(x + 2) = 0$, so $x = 3$ or $x = -2$.`,
      r`**Answer.** The positive solution is 3. Check: $\dfrac{6}{3} + \dfrac{6}{6} = 3$. ✓`,
    ],
    why: [
      r`$-2$: this is the given solution, which is negative.`,
      r`2: this factors as $(x + 3)(x - 2)$, which gives $x^2 + x - 6$, not $x^2 - x - 6$.`,
      r`6: this cancels the 6s without clearing the denominators, a step that is not allowed across a sum.`,
    ],
    strategy: 'Use x = −2 to find k, clear the denominators, and keep the positive root.',
    meta: { concepts: ['finding a constant from a solution', 'rational equations', 'factoring a quadratic'], twist: 'After finding k = 3, the student must solve the rational equation and choose the positive root.', review: teacher('k = 3; a root search finds −2 and 3.') },
    check: () => {
      const k = 6 / 6 + 2; const s = roots((x) => 6 / x + 6 / (x + k) - 3, -2.9, 20, 8e4).filter((x) => Math.abs(x) > 1e-3);
      return k === 3 && near(-3 + 6 / (k - 2), 3) && sameSet(s, [-2, 3]);
    },
  },
  {
    id: 'm-nleq-n13',
    stem: r`A rectangular photograph measures 8 inches by $L$ inches, where $L$ is a constant. With a frame 1 inch wide on every side, the total area of the photograph and frame is 120 square inches. With a frame of uniform width $x$ inches instead, the total area is 168 square inches. What is the value of $x$?`,
    answer: ['2'],
    steps: [
      r`**Find $L$.** A 1-inch frame adds 2 inches to each dimension: $(8 + 2)(L + 2) = 120$, so $L + 2 = 12$ and $L = 10$.`,
      r`**Write the framed area.** Each dimension grows by $2x$: $(8 + 2x)(10 + 2x) = 168$.`,
      r`**Simplify.** $4x^2 + 36x + 80 = 168$, so $x^2 + 9x - 22 = 0$ and $(x + 11)(x - 2) = 0$.`,
      r`**Answer.** A width cannot be negative, so $x = 2$. Check: $12 \times 14 = 168$. ✓`,
    ],
    why: [
      r`88: this is the area of the frame alone, $168 - 80$, not its width.`,
      r`$-11$: this is the other root of the quadratic, but a width cannot be negative.`,
      r`4: this adds only $x$ to each dimension, solving $(8 + x)(10 + x) = 168$; the frame is on both sides.`,
    ],
    strategy: 'Use the 1-inch frame to find L, then write (8 + 2x)(L + 2x) = 168 and keep the positive root.',
    meta: { concepts: ['finding a dimension from an area', 'area of a framed rectangle', 'solving a quadratic'], twist: 'After finding L = 10, the student must add 2x to each dimension and reject the negative root.', review: teacher('10 × 12 = 120, 12 × 14 = 168, and (8 + 4)(10 + 4) = 168 for the one-sided slip.') },
    check: () => {
      const L = 120 / 10 - 2;
      return L === 10 && sameSet(roots((x) => (8 + 2 * x) * (L + 2 * x) - 168, 0, 50), [2]) && sameSet(roots((x) => (8 + x) * (L + x) - 168, 0, 50), [4]);
    },
  },
  {
    id: 'm-nleq-n14',
    stem: r`In the equation $\dfrac{x^2 - k}{x - 3} = 2x$, $k$ is a constant. When $x = 0$, the left side of the equation equals 3. Which of the following describes all real solutions to the equation?`,
    choices: [r`No value of $x$`, r`$x = 3$ only`, r`$x = -3$ only`, r`$x = 3$ and $x = -3$`], answer: 0,
    steps: [
      r`**Find $k$.** At $x = 0$: $\dfrac{-k}{-3} = 3$, so $k = 9$.`,
      r`**Note the restriction.** The denominator $x - 3$ cannot be 0, so $x = 3$ can never be a solution.`,
      r`**Simplify and solve.** For $x \neq 3$, $\dfrac{(x + 3)(x - 3)}{x - 3} = x + 3$, and $x + 3 = 2x$ gives $x = 3$.`,
      r`**Apply the restriction.** The only candidate is the excluded value, so no value of $x$ works: choice A.`,
    ],
    why: [
      r`Correct. With $k = 9$, the only candidate, $x = 3$, makes the denominator 0.`,
      r`$x = 3$ makes the denominator 0, so the left side is undefined there.`,
      r`At $x = -3$ the left side is 0, but the right side is $-6$.`,
      r`Neither value works: 3 is excluded and $-3$ does not satisfy the equation.`,
    ],
    meta: { concepts: ['finding a constant from a value', 'simplifying rational expressions', 'excluded values'], twist: 'After finding k = 9 and simplifying, the student must notice that the only candidate is excluded.', mistakes: [null, 'Forgets the restriction and keeps x = 3.', 'Uses the zero of x + 3 instead of solving x + 3 = 2x.', 'Treats both zeros of x² − 9 as solutions.'], review: teacher('k = 9; a root search of (x² − 9)/(x − 3) − 2x away from 3 finds nothing.') },
    check: () => {
      const k = 9; const lhs = (x: number) => (x * x - k) / (x - 3);
      return near(lhs(0), 3) && !Number.isFinite(lhs(3)) && roots((x) => lhs(x) - 2 * x, -20, 2.99).length === 0 && roots((x) => lhs(x) - 2 * x, 3.01, 20).length === 0 && !near(lhs(-3), -6);
    },
  },
  {
    id: 'm-nleq-n17',
    stem: r`In the equation $\sqrt{x + k} + 5 = x$, $k$ is a constant. When $x = 2$, the value of $\sqrt{x + k}$ is 3. What value of $x$ satisfies the equation?`,
    answer: ['9'],
    steps: [
      r`**Find $k$.** $\sqrt{2 + k} = 3$, so $2 + k = 9$ and $k = 7$.`,
      r`**Isolate the radical and square.** $\sqrt{x + 7} = x - 5$, so $x + 7 = x^2 - 10x + 25$ and $x^2 - 11x + 18 = 0$.`,
      r`**Check both candidates.** $(x - 9)(x - 2) = 0$. $x = 9$: $\sqrt{16} + 5 = 9$. ✓ $x = 2$: $\sqrt{9} + 5 = 8 \neq 2$, so 2 is extraneous.`,
      r`**Answer.** 9.`,
    ],
    why: [
      r`2: this solves the squared equation but fails the original: $\sqrt{9} + 5 = 8$, not 2.`,
      r`11: this is the sum of the two candidate solutions, not a solution.`,
      r`7: this is the value of $k$, found in the first step, not a solution.`,
    ],
    strategy: 'Find k from the given value, isolate the radical, square, and check both candidates.',
    meta: { concepts: ['finding a constant from a value', 'radical equations', 'extraneous solutions'], twist: 'After finding k = 7 and squaring, the student must reject the extraneous candidate 2.', review: teacher('k = 7; √16 + 5 = 9, and a root search finds only 9.') },
    check: () => {
      const k = 9 - 2;
      return k === 7 && sameSet(roots((x) => Math.sqrt(x + k) + 5 - x, -k, 50), [9]);
    },
  },
  {
    id: 'm-nleq-n20',
    stem: r`A rectangular tablet screen has a diagonal of 13 inches and an area of 60 square inches. The sum of its length and its width is $k$ inches. What is the value of $k$?`,
    answer: ['17'],
    steps: [
      r`**Translate.** With length $l$ and width $w$: $l^2 + w^2 = 13^2 = 169$ (the diagonal is a hypotenuse) and $lw = 60$.`,
      r`**Use the square of a sum.** $k^2 = (l + w)^2 = l^2 + 2lw + w^2 = 169 + 120 = 289$.`,
      r`**Take the positive root.** Lengths are positive, so $k = \sqrt{289} = 17$.`,
      r`**Check.** $l = 12$ and $w = 5$: $144 + 25 = 169$, $12 \cdot 5 = 60$ and $12 + 5 = 17$. ✓`,
    ],
    why: [
      r`289: this is $k^2$, the square of the sum; take the square root.`,
      r`$\sqrt{229}$, about 15.1: this adds $lw$ once instead of $2lw$, using $169 + 60$.`,
      r`7: this uses $(l - w)^2 = 169 - 120 = 49$, the square of the difference, not of the sum.`,
    ],
    strategy: 'Use (l + w)² = l² + w² + 2lw with the diagonal and the area, then take the square root.',
    meta: { concepts: ['the Pythagorean theorem', 'the square of a sum', 'solving for a constant'], twist: 'After finding k² = 289, the student must take the positive square root.', review: teacher('12 and 5 give diagonal 13, area 60 and sum 17.') },
    check: () => {
      const k = Math.sqrt(169 + 2 * 60);
      return near(k, 17) && near(Math.hypot(12, 5), 13) && 12 * 5 === 60 && near(Math.sqrt(169 - 120), 7);
    },
  },
  {
    id: 'm-nleq-n21',
    stem: r`In the equation $(x - 3)(x + 2) = k$, $k$ is a constant, and $x = 4$ is a solution. What are all the solutions to the equation?`,
    choices: [r`$x = 3$ and $x = -2$`, r`$x = 3$ and $x = 4$`, r`$x = -4$ and $x = 3$`, r`$x = -3$ and $x = 4$`], answer: 3,
    steps: [
      r`**Find $k$.** At $x = 4$: $(1)(6) = 6$, so $k = 6$.`,
      r`**Do not set each factor equal to 6.** The zero-product rule works only when one side is 0. Expand: $x^2 - x - 6 = 6$, so $x^2 - x - 12 = 0$.`,
      r`**Factor.** $(x - 4)(x + 3) = 0$, so $x = 4$ or $x = -3$.`,
      r`**Answer.** Choice D. Check: $(-6)(-1) = 6$. ✓`,
    ],
    why: [
      r`These make the product 0, not $k = 6$; they come from setting each factor equal to 0.`,
      r`At $x = 3$ the product is $0 \cdot 5 = 0$, not 6, so 3 is not a solution.`,
      r`This reverses both signs: at $x = -4$ the product is $(-7)(-2) = 14$, not 6.`,
      r`Correct. With $k = 6$: $(4 - 3)(4 + 2) = 6$ and $(-3 - 3)(-3 + 2) = 6$.`,
    ],
    strategy: 'Use x = 4 to find k, move k to the left side, and factor the new quadratic.',
    meta: { concepts: ['finding a constant from a solution', 'the zero-product rule', 'factoring a quadratic'], twist: 'After finding k = 6, the student must move it to the left side before factoring.', mistakes: ['Sets each factor equal to zero, ignoring that the product is k = 6.', 'Keeps the given solution and adds the zero of the factor x − 3.', 'Reverses the signs of both solutions.', null], review: teacher('k = 6; a root search of (x − 3)(x + 2) − 6 finds −3 and 4.') },
    check: () => {
      const k = (4 - 3) * (4 + 2);
      return k === 6 && sameSet(roots((x) => (x - 3) * (x + 2) - k, -20, 20), [-3, 4]) && (-4 - 3) * (-4 + 2) === 14;
    },
  },
  {
    id: 'm-nleq-n23',
    stem: r`The height, in meters, of a ball $t$ seconds after it is thrown upward from a platform is $-5t^2 + 20t + c$, where $c$ is a constant. One second after it is thrown, the ball is 40 meters above the ground. How many seconds after it is thrown does the ball hit the ground?`,
    choices: [r`$1$`, r`$2$`, r`$4$`, r`$5$`], answer: 3,
    steps: [
      r`**Find $c$.** At $t = 1$: $-5 + 20 + c = 40$, so $c = 25$.`,
      r`**"Hits the ground" means height 0.** $-5t^2 + 20t + 25 = 0$. Divide by $-5$: $t^2 - 4t - 5 = 0$.`,
      r`**Factor.** $(t - 5)(t + 1) = 0$, so $t = 5$ or $t = -1$.`,
      r`**Answer.** Time after the throw is positive: 5 seconds, choice D.`,
    ],
    why: [
      r`1 is the other root, $-1$, with its sign dropped; a time before the throw is not meaningful here.`,
      r`2 is the time of the maximum height, $t = -\frac{20}{2(-5)}$, not the time the ball lands.`,
      r`4 is when the ball is back at the platform height, $c = 25$ meters, not at the ground.`,
      r`Correct. With $c = 25$, $-5(25) + 20(5) + 25 = 0$.`,
    ],
    strategy: 'Use the height at t = 1 to find c, then set the height to 0 and keep the positive root.',
    meta: { concepts: ['finding a constant from a value', 'quadratic models', 'choosing a meaningful root'], twist: 'After finding c = 25, the student must set the height to 0, not to the platform height, and reject t = −1.', mistakes: ['Uses the negative root −1 with its sign dropped.', 'Answers the time of the maximum height.', 'Treats the platform height, 25 meters, as the ground.', null], review: teacher('c = 25; the height is 0 at t = 5 and 25 at t = 0 and t = 4.') },
    check: () => {
      const c = 40 + 5 - 20; const h = (t: number) => -5 * t * t + 20 * t + c;
      return c === 25 && sameSet(roots(h, 0, 20), [5]) && near(h(4), 25) && near(-20 / (2 * -5), 2);
    },
  },
  {
    id: 'm-nleq-n27',
    stem: r`A boat travels 24 kilometers upstream and then 24 kilometers back downstream in a total of 5 hours. The current flows at a constant speed of $c$ kilometers per hour, and a log floating with the current travels 6 kilometers in 3 hours. What is the boat's speed in still water, in kilometers per hour?`,
    choices: [r`$4$`, r`$8$`, r`$10$`, r`$12$`], answer: 2,
    steps: [
      r`**Find $c$.** The log moves with the current: $c = 6 \div 3 = 2$.`,
      r`**Write the time equation.** With still-water speed $v$: $\dfrac{24}{v - 2} + \dfrac{24}{v + 2} = 5$.`,
      r`**Clear the denominators.** $24(v + 2) + 24(v - 2) = 5(v^2 - 4)$, so $5v^2 - 48v - 20 = 0$ and $(5v + 2)(v - 10) = 0$.`,
      r`**Answer.** A speed is positive, so $v = 10$: choice C. Check: $\frac{24}{8} + \frac{24}{12} = 3 + 2 = 5$. ✓`,
    ],
    why: [
      r`4 is the total of the current's speed added twice, $2c$; at 4 km/h the upstream leg alone takes 12 hours.`,
      r`8 is the upstream speed, $v - c$, not the speed in still water; at 8 km/h the trip takes 6.4 hours.`,
      r`Correct. With $c = 2$: $\frac{24}{8} + \frac{24}{12} = 5$ hours.`,
      r`12 is the downstream speed, $v + c$, not the speed in still water; at 12 km/h the trip takes about 4.1 hours.`,
    ],
    strategy: 'Find the current from the log, write time = distance ÷ speed for each leg, and solve the quadratic.',
    meta: { concepts: ['rates with a current', 'rational equations', 'solving a quadratic'], twist: 'After finding c = 2 from the log, the student must solve a rational equation and reject the negative root.', mistakes: ['Doubles the current speed, 2c, and treats it as the boat speed.', 'Answers the upstream speed, v − c, instead of v.', null, 'Answers the downstream speed, v + c, instead of v.'], review: teacher('c = 2; a root search over positive speeds finds v = 10.') },
    check: () => {
      const c = 6 / 3;
      return c === 2 && sameSet(roots((v) => 24 / (v - c) + 24 / (v + c) - 5, c + 0.01, 100), [10]) && near(24 / 2 + 24 / 6, 16) && near(24 / 6 + 24 / 10, 6.4);
    },
  },
  {
    id: 'm-nleq-n30',
    stem: r`In the equation $x(x - 4) = 2x - k$, $k$ is a constant, and $x = 3$ is a solution. Which of the following describes all real solutions to the equation?`,
    choices: [r`$x = -3$ only`, r`$x = 3$ only`, r`$x = 3$ and $x = 9$`, r`$x = 0$ and $x = 6$`], answer: 1,
    steps: [
      r`**Find $k$.** At $x = 3$: $3(-1) = 6 - k$, so $k = 9$.`,
      r`**Move everything to one side.** $x^2 - 4x = 2x - 9$, so $x^2 - 6x + 9 = 0$.`,
      r`**Recognize a perfect square.** $(x - 3)^2 = 0$, so $x = 3$ is the only solution.`,
      r`**Answer.** Choice B. (The discriminant $36 - 36 = 0$ confirms exactly one real solution.)`,
    ],
    why: [
      r`$-3$ has the wrong sign: $(x - 3)^2 = 0$ gives $x = 3$, and $x = -3$ gives $21 \neq -15$.`,
      r`Correct. With $k = 9$, the equation is $(x - 3)^2 = 0$, with one solution.`,
      r`9 is the value of $k$, not a second solution; at $x = 9$ the sides are 45 and 9.`,
      r`This drops the constant $k$ and solves $x^2 - 6x = 0$; with $k = 9$ the constant term is 9.`,
    ],
    meta: { concepts: ['finding a constant from a solution', 'perfect square trinomials', 'the discriminant'], twist: 'After finding k = 9, the student must see the perfect square and conclude there is one solution.', mistakes: ['Flips the sign of the solution.', null, 'Treats k = 9 as a second solution.', 'Drops the constant k and solves x² − 6x = 0.'], review: teacher('k = 9; x² − 6x + 9 = (x − 3)², and only x = 3 balances the equation.') },
    check: () => {
      const k = 6 - 3 * (3 - 4); const f = (x: number) => x * (x - 4) - (2 * x - k);
      return k === 9 && near(f(3), 0) && !near(f(-3), 0) && !near(f(9), 0) && !near(f(0), 0) && !near(f(6), 0) && near(36 - 4 * k, 0);
    },
  },
  {
    id: 'm-nleq-n32',
    stem: r`The equation $x^2 + 6x = k$, where $k$ is a constant, has $x = 4$ as one solution. What is the value of $x + 3$ for the other solution?`,
    answer: ['-7'],
    steps: [
      r`**Find $k$.** $16 + 24 = 40$, so $k = 40$.`,
      r`**Complete the square.** Add 9 to both sides: $x^2 + 6x + 9 = 49$, so $(x + 3)^2 = 49$.`,
      r`**Take square roots.** $x + 3 = 7$ or $x + 3 = -7$. The solution $x = 4$ gives $x + 3 = 7$.`,
      r`**Answer.** For the other solution, $x + 3 = -7$ (so $x = -10$). Check: $100 - 60 = 40$. ✓`,
    ],
    why: [
      r`7: this is $x + 3$ for the given solution, $x = 4$, not for the other one.`,
      r`$-10$: this is the other solution itself, not $x + 3$.`,
      r`49: this is $(x + 3)^2$; take the negative square root for the other solution.`,
    ],
    strategy: 'Use x = 4 to find k, complete the square to get (x + 3)², and take the other square root.',
    meta: { concepts: ['finding a constant from a solution', 'completing the square', 'both square roots'], twist: 'After completing the square, the student must take the negative square root, which belongs to the other solution.', review: teacher('k = 40; the solutions are 4 and −10, and −10 + 3 = −7.') },
    check: () => {
      const k = 16 + 24; const s = roots((x) => x * x + 6 * x - k, -30, 30);
      return k === 40 && sameSet(s, [-10, 4]) && Math.min(...s) + 3 === -7;
    },
  },
  {
    id: 'm-nleq-n35',
    stem: r`$$2x(x - 3) + k = x(x + 4) - 14$$ In the given equation, $k$ is a constant, and $x = 3$ is a solution. What is the sum of the solutions to the equation?`,
    answer: ['10'],
    steps: [
      r`**Find $k$.** At $x = 3$: $0 + k = 21 - 14$, so $k = 7$.`,
      r`**Expand and collect.** $2x^2 - 6x + 7 = x^2 + 4x - 14$, so $x^2 - 10x + 21 = 0$.`,
      r`**Use the sum of the roots.** The solutions add to $-\dfrac{-10}{1} = 10$.`,
      r`**Confirm.** $(x - 3)(x - 7) = 0$: the solutions are 3 and 7, and $3 + 7 = 10$. ✓`,
    ],
    why: [
      r`21: this is the product of the solutions, $\frac{c}{a}$, not their sum.`,
      r`$-10$: this uses $\frac{b}{a}$ instead of $-\frac{b}{a}$ for the sum.`,
      r`7: this is the value of $k$ (and also the other solution), not the sum of the solutions.`,
    ],
    strategy: 'Use x = 3 to find k, collect everything on one side, and use −b/a.',
    meta: { concepts: ['finding a constant from a solution', 'expanding and collecting terms', 'sum of roots'], twist: 'After finding k = 7, the student must collect the terms and use the sum of the roots.', review: teacher('k = 7; the solutions are 3 and 7.') },
    check: () => {
      const k = 3 * 7 - 14; const s = roots((x) => 2 * x * (x - 3) + k - (x * (x + 4) - 14), -20, 20);
      return k === 7 && sameSet(s, [3, 7]) && s[0] + s[1] === 10;
    },
  },
  {
    id: 'm-nleq-n36',
    stem: r`In the equation $|3x - k| = 25$, $k$ is a constant less than 36, and $x = 12$ is a solution. What is the sum of the solutions to the equation?`,
    choices: [r`$-\dfrac{14}{3}$`, r`$\dfrac{22}{3}$`, r`$\dfrac{50}{3}$`, r`$\dfrac{122}{3}$`], answer: 1,
    steps: [
      r`**Find $k$.** $|36 - k| = 25$, so $36 - k = 25$ or $36 - k = -25$: $k = 11$ or $k = 61$. Since $k < 36$, $k = 11$.`,
      r`**Split the absolute value.** $3x - 11 = 25$ gives $x = 12$; $3x - 11 = -25$ gives $x = -\dfrac{14}{3}$.`,
      r`**Add.** $12 - \dfrac{14}{3} = \dfrac{36 - 14}{3} = \dfrac{22}{3}$.`,
      r`**Answer.** Choice B. (Shortcut: the solutions are symmetric about $x = \frac{k}{3}$, so they add to $\frac{2k}{3} = \frac{22}{3}$.)`,
    ],
    why: [
      r`$-\frac{14}{3}$ is the other solution, not the sum of the two solutions.`,
      r`Correct. With $k = 11$, the solutions 12 and $-\frac{14}{3}$ add to $\frac{22}{3}$.`,
      r`$\frac{50}{3}$ subtracts the negative solution instead of adding it: $12 - \left(-\frac{14}{3}\right)$.`,
      r`$\frac{122}{3}$ uses $k = 61$, which is not less than 36; it gives the solutions 12 and $\frac{86}{3}$.`,
    ],
    strategy: 'Use x = 12 and the condition k < 36 to find k, then solve both cases and add.',
    meta: { concepts: ['finding a constant from a solution', 'absolute value equations', 'symmetry of solutions'], twist: 'The solution gives two possible values of k, and the student must use k < 36 before solving both cases.', mistakes: ['Answers the other solution instead of the sum.', null, 'Subtracts the negative solution instead of adding it.', 'Uses k = 61, ignoring the condition k < 36.'], review: teacher('k = 11; the solutions are 12 and −14/3; k = 61 would give 12 and 86/3.') },
    check: () => {
      const ks = [36 - 25, 36 + 25].filter((k) => k < 36); const k = ks[0];
      const s = roots((x) => Math.abs(3 * x - k) - 25, -20, 40);
      const s61 = roots((x) => Math.abs(3 * x - 61) - 25, -20, 40);
      return ks.length === 1 && k === 11 && sameSet(s, [-14 / 3, 12]) && near(s[0] + s[1], 22 / 3) && near(s61[0] + s61[1], 122 / 3);
    },
  },
  {
    id: 'm-nleq-n38',
    stem: r`For a certain constant $k$, both sides of $3x(x - 2) + k = x(x + 9) - 10$ are equal when $x = 6$. There is exactly one other value of $x$ that makes the two sides equal. What is that value?`,
    answer: ['3/2', '1.5'],
    steps: [
      r`**Find $k$.** At $x = 6$: $3(6)(4) + k = 6(15) - 10$, so $72 + k = 80$ and $k = 8$.`,
      r`**Expand and collect.** $3x^2 - 6x + 8 = x^2 + 9x - 10$, so $2x^2 - 15x + 18 = 0$.`,
      r`**Factor.** $(2x - 3)(x - 6) = 0$, so $x = 6$ or $x = \dfrac{3}{2}$.`,
      r`**Answer.** The other solution is $\dfrac{3}{2}$. (The product of the roots is $\frac{18}{2} = 9$, and $9 \div 6 = 1.5$.)`,
    ],
    why: [
      r`6: this is the given solution; the question asks for the other one.`,
      r`7.5: this is the sum of the solutions, $\frac{15}{2}$, not the other solution.`,
      r`3: this divides the constant 18 by 6 without first dividing by the leading coefficient 2.`,
    ],
    strategy: 'Use x = 6 to find k, collect the terms, then factor or use the product of the roots.',
    meta: { concepts: ['finding a constant from a solution', 'expanding and collecting terms', 'product of roots'], twist: 'After finding k = 8 and collecting terms, the student must find the second root, dividing by the leading coefficient.', review: teacher('k = 8; the solutions are 1.5 and 6.') },
    check: () => {
      const k = 6 * 15 - 10 - 3 * 6 * 4; const s = roots((x) => 3 * x * (x - 2) + k - (x * (x + 9) - 10), -20, 20);
      return k === 8 && sameSet(s, [1.5, 6]);
    },
  },
  {
    id: 'm-nleq-n39',
    stem: r`Substituting 10 for $x$ makes $(x - 3)^2 = k(x - 3) + 21$ true, where $k$ is a constant. If every value of $x$ that makes it true is multiplied together, what is the result?`,
    choices: [r`$-21$`, r`$0$`, r`$10$`, r`$21$`], answer: 1,
    steps: [
      r`**Find $k$.** At $x = 10$: $49 = 7k + 21$, so $k = 4$.`,
      r`**Substitute $u = x - 3$.** $u^2 = 4u + 21$, so $u^2 - 4u - 21 = 0$ and $(u - 7)(u + 3) = 0$.`,
      r`**Return to $x$.** $u = 7$ gives $x = 10$, and $u = -3$ gives $x = 0$.`,
      r`**Multiply.** $10 \times 0 = 0$: choice B.`,
    ],
    why: [
      r`$-21$ is the product of the values of $u = x - 3$, which are 7 and $-3$, not of the values of $x$.`,
      r`Correct. With $k = 4$, the solutions are 10 and 0, so the product is 0.`,
      r`10 is the given solution, not the product of the two solutions.`,
      r`21 reads the constant term of the equation as the product, without converting from $u$ back to $x$.`,
    ],
    strategy: 'Use x = 10 to find k, solve for u = x − 3, then convert back to x before multiplying.',
    meta: { concepts: ['finding a constant from a solution', 'substitution u = x − 3', 'product of roots'], twist: 'After finding k = 4 and solving for u, the student must convert back to x, which gives the solution 0.', mistakes: ['Uses the product of the u-values instead of the x-values.', null, 'Answers the given solution instead of the product.', 'Reads the constant term as the product without converting to x.'], review: teacher('k = 4; the solutions are 0 and 10.') },
    check: () => {
      const k = (49 - 21) / 7; const s = roots((x) => (x - 3) ** 2 - k * (x - 3) - 21, -20, 20);
      return k === 4 && sameSet(s, [0, 10]) && near(s[0] * s[1], 0) && 7 * -3 === -21;
    },
  },
  {
    id: 'm-nleq-n41',
    stem: r`In the equation $\sqrt{4x + k} = x + 2$, $k$ is a constant, and $x = 1$ is a solution. What are all the real solutions to the equation?`,
    choices: [r`$x = 1$ only`, r`$x = -1$ only`, r`$x = -1$ and $x = 1$`, r`$x = 1$ and $x = 5$`], answer: 2,
    steps: [
      r`**Find $k$.** At $x = 1$: $\sqrt{4 + k} = 3$, so $k = 5$.`,
      r`**Square both sides.** $4x + 5 = x^2 + 4x + 4$, so $x^2 = 1$ and $x = \pm 1$.`,
      r`**Check each candidate.** $x = 1$: $\sqrt{9} = 3 = 1 + 2$. ✓ $x = -1$: $\sqrt{1} = 1 = -1 + 2$. ✓`,
      r`**Answer.** Both work: choice C. (Squaring can create false solutions, but here $x + 2$ is positive for both.)`,
    ],
    why: [
      r`$x = -1$ also satisfies the original equation, since $\sqrt{1} = 1$ and $-1 + 2 = 1$.`,
      r`$x = 1$ is given as a solution, and it works: $\sqrt{9} = 3 = 1 + 2$.`,
      r`Correct. With $k = 5$, neither candidate is extraneous.`,
      r`5 is the value of $k$, not a solution; at $x = 5$ the sides are 5 and 7.`,
    ],
    meta: { concepts: ['finding a constant from a solution', 'radical equations', 'checking candidates'], twist: 'After finding k = 5 and squaring, the student must check both candidates and keep both.', mistakes: ['Assumes −1 must be extraneous without checking it.', 'Ignores the given solution 1.', null, 'Treats k = 5 as a second solution.'], review: teacher('k = 5; a root search of √(4x + 5) − (x + 2) finds −1 and 1.') },
    check: () => {
      const k = 9 - 4;
      return k === 5 && sameSet(roots((x) => Math.sqrt(4 * x + k) - (x + 2), -1.25, 20), [-1, 1]) && !near(Math.sqrt(4 * 5 + k), 5 + 2);
    },
  },
  {
    id: 'm-nleq-n42',
    stem: r`The equation $x^2 - kx + 2 = 0$, where $k$ is a constant, has the solution $x = 4 + \sqrt{14}$. If $x$ is either solution of the equation, what is the value of $x^2 + \dfrac{4}{x^2}$?`,
    answer: ['60'],
    steps: [
      r`**Divide by $x$.** $x = 0$ is not a solution, so dividing is safe: $x - k + \dfrac{2}{x} = 0$, so $x + \dfrac{2}{x} = k$ for either solution.`,
      r`**Find $k$.** With $x = 4 + \sqrt{14}$: $\dfrac{2}{x} = \dfrac{2(4 - \sqrt{14})}{16 - 14} = 4 - \sqrt{14}$, so $k = (4 + \sqrt{14}) + (4 - \sqrt{14}) = 8$.`,
      r`**Square.** $\left(x + \dfrac{2}{x}\right)^2 = x^2 + 4 + \dfrac{4}{x^2}$, so $x^2 + \dfrac{4}{x^2} = k^2 - 4$.`,
      r`**Answer.** $64 - 4 = 60$.`,
    ],
    why: [
      r`64: this is $k^2$; squaring $x + \frac{2}{x}$ also produces the cross term $2 \cdot x \cdot \frac{2}{x} = 4$, which must be subtracted.`,
      r`8: this is $k = x + \frac{2}{x}$, which still has to be squared.`,
      r`68: this adds the cross term 4 instead of subtracting it.`,
    ],
    concept: 'Dividing a quadratic by x turns it into a statement about x + c/x, which can then be squared.',
    strategy: 'Divide the equation by x to see that x + 2/x = k, find k from the given solution, then square.',
    trap: 'Forgetting the cross term when squaring x + 2/x.',
    remember: '(x + 2/x)² = x² + 4 + 4/x².',
    meta: { concepts: ['dividing an equation by x', 'rationalizing a denominator', 'the square of a sum'], twist: 'After finding k = 8, the student must square x + 2/x and remove the cross term 4.', review: teacher('k = 8; both roots 4 ± √14 give x² + 4/x² = 60.') },
    check: () => {
      const x = 4 + Math.sqrt(14); const k = x + 2 / x; const s = roots((t) => t * t - k * t + 2, 0.01, 20);
      return near(k, 8) && s.length === 2 && s.every((t) => near(t * t + 4 / (t * t), 60, 1e-6));
    },
  },
  {
    id: 'm-nleq-n44',
    stem: r`In the equation $4^x - k \cdot 2^x + 8 = 0$, $k$ is a constant, and $x = 1$ is a solution. What is the sum of all solutions to the equation?`,
    answer: ['3'],
    steps: [
      r`**Find $k$.** At $x = 1$: $4 - 2k + 8 = 0$, so $k = 6$.`,
      r`**Substitute $u = 2^x$.** $4^x = u^2$, so $u^2 - 6u + 8 = 0$ and $(u - 2)(u - 4) = 0$.`,
      r`**Return to $x$.** $2^x = 2$ gives $x = 1$, and $2^x = 4$ gives $x = 2$.`,
      r`**Add.** $1 + 2 = 3$.`,
    ],
    why: [
      r`6: this adds the values of $u = 2^x$ (2 and 4), which is also $k$, not the values of $x$.`,
      r`2: this is only the new solution, $x = 2$; the given solution $x = 1$ must be added.`,
      r`8: this multiplies the values of $u$; the question asks for the sum of the $x$-values.`,
    ],
    strategy: 'Use x = 1 to find k, substitute u = 2^x, solve, and convert back to x.',
    meta: { concepts: ['finding a constant from a solution', 'exponential equations', 'substitution u = 2^x'], twist: 'After finding k = 6 and solving for u, the student must convert back to x before adding.', review: teacher('k = 6; a root search finds x = 1 and x = 2.') },
    check: () => {
      const k = (4 + 8) / 2; const s = roots((x) => 4 ** x - k * 2 ** x + 8, -5, 6);
      return k === 6 && sameSet(s, [1, 2]) && near(s[0] + s[1], 3);
    },
  },
  {
    id: 'm-nleq-n45',
    stem: r`In the equation $\dfrac{x}{x - 2} = \dfrac{k}{x - 2} + 3$, $k$ is a constant. For which value of $k$ does the equation have no solution?`,
    choices: [r`$-1$`, r`$2$`, r`$6$`, r`$10$`], answer: 1,
    steps: [
      r`**Clear the denominators.** Multiply every term by $x - 2$: $x = k + 3(x - 2)$.`,
      r`**Solve for $x$.** $x = k + 3x - 6$, so $-2x = k - 6$ and $x = \dfrac{6 - k}{2}$.`,
      r`**Apply the restriction.** $x = 2$ makes the denominators zero. The candidate is $x = 2$ exactly when $\dfrac{6 - k}{2} = 2$, that is, $k = 2$.`,
      r`**Answer.** With $k = 2$, the only candidate is excluded, so there is no solution: choice B.`,
    ],
    why: [
      r`$-1$ forgets to multiply the 3 by $x - 2$, getting $x = k + 3$, and then sets $k + 3 = 2$.`,
      r`Correct. With $k = 2$, the only candidate is $x = 2$, which makes the denominators zero.`,
      r`6 makes the candidate $x = 0$, which is allowed: $\frac{0}{-2} = \frac{6}{-2} + 3$ is true.`,
      r`10 sets the candidate equal to $-2$ instead of 2; then $x = -2$ is an allowed solution.`,
    ],
    concept: 'A rational equation has no solution when every candidate is a value that makes a denominator zero.',
    strategy: 'Solve for x in terms of k, then find the k that sends the candidate to the excluded value 2.',
    trap: 'Thinking a candidate of 0 means no solution, or confusing 2 with −2.',
    remember: 'Excluded values come from the denominators: here only x = 2.',
    meta: { concepts: ['rational equations', 'solutions in terms of a constant', 'excluded values'], twist: 'After solving x = (6 − k)/2, the student must set the candidate equal to the excluded value and solve for k.', mistakes: ['Forgets to multiply 3 by x − 2 when clearing the denominators.', null, 'Assumes a candidate of 0 means there is no solution.', 'Confuses the excluded value 2 with −2.'], review: teacher('k = 2 leaves only x = 2; k = −1, 6 and 10 give the solutions 3.5, 0 and −2.') },
    check: () => {
      const sols = (k: number) => roots((x) => x / (x - 2) - k / (x - 2) - 3, -20, 1.99, 8e4).concat(roots((x) => x / (x - 2) - k / (x - 2) - 3, 2.01, 20, 8e4));
      return sols(2).length === 0 && sameSet(sols(-1), [3.5]) && sameSet(sols(6), [0]) && sameSet(sols(10), [-2]);
    },
  },
  {
    id: 'm-nleq-n47',
    stem: r`$$y = x^2 - 4x + k$$ $$y = 2x - 2$$ In the given system of equations, $k$ is a constant, and the graphs of the equations in the $xy$-plane intersect at the point $(3, 4)$. How many distinct real solutions does the system have?`,
    choices: ['Zero', 'Exactly one', 'Exactly two', 'Infinitely many'], answer: 1,
    steps: [
      r`**Find $k$.** $(3, 4)$ is on the parabola: $9 - 12 + k = 4$, so $k = 7$.`,
      r`**Set the expressions for $y$ equal.** $x^2 - 4x + 7 = 2x - 2$, so $x^2 - 6x + 9 = 0$.`,
      r`**Solve.** $(x - 3)^2 = 0$ has the single root $x = 3$, giving the point $(3, 4)$.`,
      r`**Interpret.** The line touches the parabola at exactly one point (it is tangent): choice B.`,
    ],
    why: [
      r`The graphs do meet: the point $(3, 4)$ is given as an intersection, and the discriminant is 0, not negative.`,
      r`Correct. With $k = 7$, the equation $(x - 3)^2 = 0$ has one root, so the line is tangent to the parabola.`,
      r`Two solutions would need a positive discriminant; here it is $36 - 36 = 0$.`,
      r`A line and a parabola cannot coincide, so they cannot share infinitely many points.`,
    ],
    meta: { concepts: ['finding a constant from a point', 'systems of a parabola and a line', 'the discriminant'], twist: 'After finding k = 7, the student must check whether the given intersection is the only one.', mistakes: ['Ignores the given intersection point.', null, 'Assumes a line always crosses a parabola twice.', 'Treats the line and the parabola as the same graph.'], review: teacher('k = 7; x² − 6x + 9 has the single root 3.') },
    check: () => {
      const k = 4 - 9 + 12;
      return k === 7 && sameSet(roots((x) => x * x - 4 * x + k - (2 * x - 2), -20, 20), [3]) && 36 - 4 * 9 === 0;
    },
  },
  {
    id: 'm-nleq-n48',
    stem: r`In the equation $\sqrt{2x + k} = x + 2$, $k$ is a constant. When both sides of the equation are squared, $x = -3$ is a solution of the resulting equation. What is the solution to the original equation?`,
    answer: ['1'],
    steps: [
      r`**Find $k$.** The squared equation is $2x + k = (x + 2)^2$. At $x = -3$: $-6 + k = 1$, so $k = 7$.`,
      r`**Solve the squared equation.** $2x + 7 = x^2 + 4x + 4$, so $x^2 + 2x - 3 = 0$ and $(x + 3)(x - 1) = 0$.`,
      r`**Check each candidate in the original.** $x = 1$: $\sqrt{9} = 3 = 1 + 2$. ✓ $x = -3$: $\sqrt{1} = 1$, but $-3 + 2 = -1$, so $-3$ is extraneous.`,
      r`**Answer.** The only solution is 1.`,
    ],
    why: [
      r`$-3$: this solves the squared equation but not the original; the right side would be $-1$, and a square root is never negative.`,
      r`$-2$: this is the sum of the two candidates, not a solution.`,
      r`7: this is the value of $k$, found in the first step, not a solution.`,
    ],
    strategy: 'Use the squared equation at x = −3 to find k, solve it, and check both candidates in the original.',
    meta: { concepts: ['finding a constant from a solution', 'radical equations', 'extraneous solutions'], twist: 'After finding k = 7, the student must recognize that the given candidate −3 is extraneous.', review: teacher('k = 7; a root search of √(2x + 7) − (x + 2) finds only 1.') },
    check: () => {
      const k = 1 + 6;
      return k === 7 && sameSet(roots((x) => Math.sqrt(2 * x + k) - (x + 2), -3.5, 20), [1]);
    },
  },
  {
    id: 'm-nleq-n50',
    stem: r`A ball is thrown upward from the top of a building. Its height above the ground, in feet, $t$ seconds after it is thrown is $-16t^2 + vt + 80$, where $v$ is a constant. One second after it is thrown, the ball is 128 feet above the ground. For how many seconds is the ball at least 128 feet above the ground?`,
    answer: ['2'],
    steps: [
      r`**Find $v$.** At $t = 1$: $-16 + v + 80 = 128$, so $v = 64$.`,
      r`**Set up the inequality.** $-16t^2 + 64t + 80 \ge 128$, so $-16t^2 + 64t - 48 \ge 0$. Divide by $-16$ and flip the sign: $t^2 - 4t + 3 \le 0$.`,
      r`**Solve.** $(t - 1)(t - 3) \le 0$ holds for $1 \le t \le 3$.`,
      r`**Answer the question asked.** The ball is at least 128 feet high from $t = 1$ to $t = 3$: $3 - 1 = 2$ seconds.`,
    ],
    why: [
      r`3: this is the time the ball comes back down to 128 feet, not the length of the interval.`,
      r`5: this is the time the ball hits the ground.`,
      r`64: this is the value of $v$, found in the first step, not a length of time.`,
    ],
    strategy: 'Use the height at t = 1 to find v, solve the quadratic inequality, and subtract the endpoint times.',
    meta: { concepts: ['finding a constant from a value', 'quadratic inequalities', 'interpreting an interval'], twist: 'After finding v = 64 and the times 1 and 3, the student must report the length of the interval.', review: teacher('v = 64; the height is 128 at t = 1 and t = 3, above 128 between, and 0 at t = 5.') },
    check: () => {
      const v = 128 + 16 - 80; const h = (t: number) => -16 * t * t + v * t + 80;
      const above = ints(0, 600).map((i) => i / 100).filter((t) => h(t) >= 128 - 1e-9);
      return v === 64 && near(Math.max(...above) - Math.min(...above), 2) && sameSet(roots(h, 0, 20), [5]);
    },
  },
  {
    id: 'm-nleq-n51',
    stem: r`$$y = x^2 - k$$ $$y = 2x$$ In the given system of equations, $k$ is a constant. The graphs of the equations in the $xy$-plane intersect at the point $(-1, -2)$ and at one other point. What is the $y$-coordinate of the other point?`,
    answer: ['6'],
    steps: [
      r`**Find $k$.** $(-1, -2)$ is on the parabola: $1 - k = -2$, so $k = 3$.`,
      r`**Set the $y$-values equal.** $x^2 - 3 = 2x$, so $x^2 - 2x - 3 = 0$ and $(x - 3)(x + 1) = 0$.`,
      r`**Find the other point.** $x = -1$ is the given point, so the other is $x = 3$, with $y = 2(3) = 6$.`,
      r`**Check.** On the parabola: $9 - 3 = 6$. ✓`,
    ],
    why: [
      r`3: this is the $x$-coordinate of the other point (and also $k$), not its $y$-coordinate.`,
      r`$-2$: this is the $y$-coordinate of the given point, not the other one.`,
      r`2: this uses $k = -1$, a sign slip; then $x^2 + 1 = 2x$ has only the root 1.`,
    ],
    strategy: 'Use the given point to find k, solve for the x-coordinates, and find y for the new one.',
    meta: { concepts: ['finding a constant from a point', 'systems of a parabola and a line', 'factoring a quadratic'], twist: 'After finding k = 3 and the x-coordinates, the student must pick the new point and find its y-coordinate.', review: teacher('k = 3; the intersections are (−1, −2) and (3, 6).') },
    check: () => {
      const k = 1 + 2; const xs = roots((x) => x * x - k - 2 * x, -20, 20);
      return k === 3 && sameSet(xs, [-1, 3]) && 2 * Math.max(...xs) === 6;
    },
  },
  {
    id: 'm-nleq-n52',
    stem: r`In the equation $\dfrac{k}{x - 2} + 1 = \dfrac{12}{x^2 - 4}$, $k$ is a constant. When every term is multiplied by $x^2 - 4$, the resulting equation has $x = 2$ as a solution. What is the solution to the original equation?`,
    answer: ['-5'],
    steps: [
      r`**Find $k$.** Multiplying by $x^2 - 4 = (x - 2)(x + 2)$ gives $k(x + 2) + x^2 - 4 = 12$. At $x = 2$: $4k + 0 = 12$, so $k = 3$.`,
      r`**Solve the cleared equation.** $3(x + 2) + x^2 - 4 = 12$, so $x^2 + 3x - 10 = 0$ and $(x + 5)(x - 2) = 0$.`,
      r`**Apply the restrictions.** $x = 2$ (and $x = -2$) make a denominator of the original zero, so 2 is extraneous.`,
      r`**Answer.** The solution is $-5$. Check: $\dfrac{3}{-7} + 1 = \dfrac{4}{7}$ and $\dfrac{12}{21} = \dfrac{4}{7}$. ✓`,
    ],
    why: [
      r`2: this root of the cleared equation makes the original denominators zero, so it is extraneous.`,
      r`$-3$: this is the sum of the two candidate roots, not a solution.`,
      r`3: this is the value of $k$, found in the first step, not a solution.`,
    ],
    strategy: 'Use x = 2 in the cleared equation to find k, solve it, and reject the excluded value.',
    meta: { concepts: ['finding a constant from a solution', 'rational equations', 'extraneous solutions'], twist: 'After finding k = 3, the student must reject the given root 2 because it makes the original undefined.', review: teacher('k = 3; a root search of the original away from ±2 finds only −5.') },
    check: () => {
      const k = 12 / 4; const f = (x: number) => k / (x - 2) + 1 - 12 / (x * x - 4);
      const s = [...roots(f, -20, -2.01, 8e4), ...roots(f, -1.99, 1.99, 8e4), ...roots(f, 2.01, 20, 8e4)];
      return k === 3 && sameSet(s, [-5]);
    },
  },
];
