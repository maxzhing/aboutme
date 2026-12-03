/**
 * Linear equations in two variables (lin2), brought to the Stellify question standard as patches (same ids).
 * Medium questions keep their content, with the mistake behind each wrong choice, a review and an independent check
 * recorded. Hard tiers that used only numbers, or used a letter only to name the answer (such as "the x-intercept is
 * (a, 0); what is a?"), were rebuilt around a constant that must be found from a condition, with an extra final step.
 * Hard tiers that already worked with a constant keep their content and record their topics and twist. Every `check`
 * recomputes the answer from scratch and, where it can, confirms that each wrong choice or common wrong answer is what
 * its recorded mistake produces.
 */
import type { RawQuestion } from '@/lib/types';
import { near, r } from '../kit';

type Patch = Partial<RawQuestion> & { id: string };
const REVIEWED = '2026-12-03';
const teacher = (s: string) => ({ teacher: `AI teacher pass (Stellify): ${s}`, bias: 'AI bias and clarity pass (Stellify): neutral everyday or school context, no regional, cultural or income assumptions, plain wording with no double negatives.', date: REVIEWED });

export const LIN2_STD: Patch[] = [
  // ---- medium: content kept, evidence recorded ----
  {
    id: 'm-lin2-01',
    meta: { mistakes: ['Answers the slope of ℓ itself, 3/4, which is the slope of a parallel line.', 'Changes the sign but does not take the reciprocal.', 'Takes the reciprocal but does not change the sign.', null], review: teacher('3x − 4y = 24 gives y = (3/4)x − 6, and (3/4)(−4/3) = −1.') },
  },
  { id: 'm-lin2-02', meta: { review: teacher('14(54) = 756; 9s = 504 gives s = 56.') } },
  {
    id: 'm-lin2-n1',
    meta: { mistakes: [null, 'Answers the coefficient of y, −2, instead of the intercept.', 'Answers the slope, 2, from y = 2x − 5.', 'Drops the negative sign when dividing 10 by −2.'], review: teacher('x = 0 gives −2y = 10, so y = −5.') },
  },
  { id: 'm-lin2-n8', meta: { review: teacher('y = 0 gives 5x = 20, so x = 4.') } },
  { id: 'm-lin2-n12', meta: { review: teacher('y = (4/5)x − 6, so the slope is 4/5.') } },
  { id: 'm-lin2-n16', meta: { review: teacher('24 + 4y = 48 gives y = 6.') } },

  // ---- hard tiers: content kept, topics and twist recorded ----
  {
    id: 'm-lin2-04',
    meta: { concepts: ['intercepts as points', 'the slope formula with constants', 'substituting a relationship between constants'], twist: 'After writing the slope as −b/a, the student must substitute a = 3b and simplify, which needs b ≠ 0.', mistakes: ['Inverts the ratio, computing −a/b (run over rise).', 'Inverts the ratio and drops the negative sign.', null, 'Drops the negative sign by subtracting the coordinates in different orders.'], review: teacher('slope −b/a = −b/(3b) = −1/3; for b = 2, the points (6, 0) and (0, 2) give −1/3.') },
  },
  {
    id: 'm-lin2-06',
    meta: { concepts: ['slopes of lines in standard form with a constant', 'perpendicular slopes', 'solving a rational equation'], twist: 'The perpendicular condition gives the rational equation 2a/(6(a − 1)) = −1, which must be cleared and solved.', review: teacher('a = 3/4 gives slopes −1/8 and 8, whose product is −1.') },
  },
  {
    id: 'm-lin2-07',
    meta: { concepts: ['the intersection of two lines', 'a point with equal coordinates', 'solving for a slope'], twist: 'The intersection point must be found from x + y = 9 and x = y before line ℓ gives m.', review: teacher('(4.5, 4.5) is on x + y = 9, and 4.5 = 4.5m + 3 gives m = 1/3.') },
  },
  {
    id: 'm-lin2-08',
    meta: { concepts: ['intercepts of a line in standard form', 'the area of a right triangle', 'solving a quadratic with a sign condition'], twist: 'The area gives c² = 1,296, and the positive root must be chosen.', review: teacher('with c = 36 the intercepts are 9 and 12, and the area is 54.') },
  },
  {
    id: 'm-c-lin2-01',
    meta: { concepts: ['finding a constant from a point', 'slope from standard form'], twist: 'After finding k = 3, the student must rewrite the line to read its slope.', mistakes: ['Drops the sign of B, using −6/3 instead of −6/(−3).', 'Inverts the slope, using B/A instead of −A/B.', null, 'Answers k = 3 instead of the slope.'], review: teacher('30 − 4k = 18 gives k = 3, and 6x − 3y = 18 is y = 2x − 6.') },
  },
  {
    id: 'm-c-lin2-03',
    why: [
      r`3 drops the negative sign in $-\frac{2}{c}$; with $c = 3$ the slope is $-\frac{2}{3}$.`,
      r`$-\frac{4}{3}$ sets the product of the slopes equal to 1, $\left(-\frac{2}{c}\right)\left(\frac{2}{3}\right) = 1$, instead of making the slopes equal.`,
      r`$\frac{4}{3}$ makes the lines perpendicular, since $\left(-\frac{2}{c}\right)\left(\frac{2}{3}\right) = -1$ when $c = \frac{4}{3}$; parallel lines need equal slopes.`,
      r`Correct. Both lines have slope $\frac{2}{3}$ and different intercepts.`,
    ],
    meta: { concepts: ['slope from standard form with a constant', 'parallel lines: equal slopes, different intercepts'], twist: 'After matching the slopes, the student must check that the lines are distinct, not the same line.', mistakes: ['Drops the negative sign in −2/c, so c = 3.', 'Sets the product of the slopes equal to 1 instead of making the slopes equal.', 'Uses the perpendicular condition, a product of −1, instead of equal slopes.', null], review: teacher('c = −3 gives slope 2/3 for both lines; 2x − 3y = 7 and 4x − 6y = 1 are distinct.') },
  },
  {
    id: 'm-lin2-n4',
    meta: { concepts: ['a linear equation in two variables as a trade-off', 'converting a change in dollars into a count', 'an answer in terms of a constant'], twist: 'The extra value of the cans, 0.07p dollars, must be converted into bottles at 0.04 dollars each.', mistakes: [null, 'Inverts the ratio of the values, using 0.04/0.07.', 'Uses the cans’ value in cents as if each bottle were worth 1 cent.', 'Subtracts the prices instead of dividing the cans’ value by a bottle’s value.'], review: teacher('0.07p ÷ 0.04 = 7p/4; for p = 4, 0.28 dollars are added and removed.') },
  },
  {
    id: 'm-lin2-n5',
    meta: { concepts: ['slope from standard form', 'perpendicular slopes', 'solving for a constant inside a slope'], twist: 'The required slope is −3, but the slope is written as k − 1, so 1 must be added to find k.', review: teacher('the given slope is 1/3; k − 1 = −3 gives k = −2.') },
  },
  {
    id: 'm-lin2-n7',
    meta: { concepts: ['lines that do not intersect are parallel', 'slope from standard form', 'comparing intercepts'], twist: 'After matching the slopes, the student must check that the intercepts differ, so the lines never meet.', review: teacher('both slopes are −2/3, and the intercepts 4 and 1 differ.') },
  },
  {
    id: 'm-lin2-n15',
    why: [
      r`$-5$ keeps the negative sign but uses the run, 5, as the change in $y$.`,
      r`Correct. Slope $-\tfrac{2}{5}$ over a run of 5 gives $-2$.`,
      r`2 has the wrong sign; the line slopes downward, so $y$ decreases as $x$ increases.`,
      r`5 is the change in $x$, not the change in $y$.`,
    ],
    meta: { concepts: ['slope from standard form', 'rise over run with unknown coordinates'], twist: 'The value of a is never needed: on a line, the same run always gives the same rise.', mistakes: ['Uses the run of 5 as the rise, keeping only the negative sign of the slope.', null, 'Drops the negative sign of the slope.', 'Answers the change in x, 5, instead of the change in y.'], review: teacher('a slope of −2/5 over a run of 5 gives c − b = −2 for any a.') },
  },
  {
    id: 'm-lin2-n18',
    meta: { concepts: ['slope from two points with constants', 'moving along a line by a given run'], twist: 'The run to the new point is −9, opposite in direction to the given run, so the rise changes sign.', mistakes: ['Gets the direction wrong: moving left on a line with negative slope makes y larger.', 'Uses the rise for a run of 6, not 9.', null, 'Copies the change in x as the change in y, ignoring the slope.'], review: teacher('the slope is −2/3, so a run of −9 gives a rise of 6 and c = b + 6.') },
  },
  {
    id: 'm-lin2-n19',
    meta: { concepts: ['intercepts of a line in standard form', 'translating "twice" into an equation', 'solving for a constant'], twist: 'The y-intercept is 30/k, so the condition becomes an equation with k in a denominator.', review: teacher('5x + 10y = 30 has intercepts 6 and 3.') },
  },
  {
    id: 'm-lin2-n22',
    meta: { concepts: ['a line through two points', 'a point whose coordinates depend on a constant', 'solving a linear equation'], twist: 'The point (k, 3k) must satisfy y = 2x − 1, which gives 3k = 2k − 1.', review: teacher('the line is y = 2x − 1, and (−1, −3) lies on it.') },
  },
  {
    id: 'm-lin2-n24',
    meta: { concepts: ['a line through two points', 'the intersection with the line y = x', 'solving a linear equation'], twist: 'The point (p, p) has equal coordinates, so p must satisfy p = −(3/4)p + 7.', review: teacher('y = −0.75x + 7 passes through (8, 1), (−4, 10) and (4, 4).') },
  },

  // ---- hard tiers: rebuilt around a constant with an extra final step ----
  {
    id: 'm-lin2-03',
    stem: r`In the $xy$-plane, line $k$ passes through the point $(-2, 9)$ and is parallel to the line with equation $5x + 2y = 7$. The point $(a, -1)$, where $a$ is a constant, also lies on line $k$. What is the value of $a$?`,
    choices: ['$-6$', '$\\dfrac{9}{5}$', '$2$', '$6$'], answer: 2,
    steps: [
      r`**Parallel lines in standard form share their $x$- and $y$-coefficients**, because those coefficients set the slope. So line $k$ is $5x + 2y = c$ for some constant $c$.`,
      r`**Use the known point.** Substitute $(-2, 9)$: $5(-2) + 2(9) = -10 + 18 = 8$, so line $k$ is $5x + 2y = 8$.`,
      r`**Use the second point.** Substitute $(a, -1)$: $5a + 2(-1) = 8$, so $5a = 10$ and $a = 2$.`,
    ],
    why: [
      r`$-6$ uses a line with slope $+\frac{5}{2}$, $5x - 2y = -28$; a parallel line keeps the slope $-\frac{5}{2}$.`,
      r`$\frac{9}{5}$ puts the point on the given line, $5a - 2 = 7$, instead of on line $k$.`,
      r`Correct. Line $k$ is $5x + 2y = 8$, and $5a + 2(-1) = 8$ gives $a = 2$.`,
      r`$6$ comes from a sign error, $5(-2) + 2(9) = 28$, which gives the line $5x + 2y = 28$ and $5a - 2 = 28$.`,
    ],
    strategy: 'Keep the left side 5x + 2y and plug in (−2, 9) to get the constant, then plug in (a, −1) to find a.',
    trap: 'Using the given line instead of line k, or flipping the sign of the slope.',
    meta: { concepts: ['parallel lines in standard form', 'a line through a point', 'finding a missing coordinate'], twist: 'After writing line k, the student must use the second point to find a.', mistakes: ['Flips the sign of the slope, using the line 5x − 2y = −28.', 'Uses the given line 5x + 2y = 7 instead of line k.', null, 'Makes a sign error with 5(−2), getting the line 5x + 2y = 28.'], review: teacher('line k is 5x + 2y = 8, and (2, −1) gives 10 − 2 = 8.') },
    check: () => { const c = 5 * -2 + 2 * 9, a = (c + 2) / 5; return near(c, 8) && near(a, 2) && near((-28 - 2) / 5, -6) && near((7 + 2) / 5, 9 / 5) && near((28 + 2) / 5, 6) && near(5 * -2 - 2 * 9, -28); },
  },
  {
    id: 'm-lin2-05',
    stem: r`A shopper spends exactly \$60 on $x$ pounds of oats at \$2.50 per pound and $y$ pounds of almonds at $k$ dollars per pound, so $2.5x + ky = 60$. Buying 4 more pounds of oats and 2 fewer pounds of almonds would also cost exactly \$60. How many pounds of almonds could the shopper buy for exactly \$60 if the shopper bought no oats?`,
    choices: ['$5$', '$12$', '$24$', '$30$'], answer: 1,
    steps: [
      r`**Balance the dollars.** 4 more pounds of oats cost $4(2.50) = 10$ dollars more, so 2 fewer pounds of almonds must cost 10 dollars less: $2k = 10$, and $k = 5$.`,
      r`**No oats.** With $x = 0$, the equation is $5y = 60$.`,
      r`**Solve.** $y = 12$ pounds of almonds. (This is the $y$-intercept of the graph of $2.5x + 5y = 60$.)`,
    ],
    why: [
      r`$5$ is the price of almonds, $k$, in dollars per pound, not a number of pounds.`,
      r`Correct. $2k = 10$ gives $k = 5$, and with no oats, $5y = 60$ gives $y = 12$.`,
      r`$24$ is the number of pounds of oats the shopper could buy with no almonds, $60 \div 2.5$.`,
      r`$30$ divides 60 by 2, the number of pounds of almonds given up, instead of by the price $k = 5$.`,
    ],
    concept: 'In ax + by = c, a change in x must be balanced by a change in y worth the same number of dollars.',
    strategy: 'Think in dollars: the extra oats cost 10 dollars, so 2 pounds of almonds are worth 10 dollars. Then set x = 0.',
    trap: 'Trading pounds one for one, or dividing by the wrong price.',
    remember: 'With no oats, x = 0: the answer is the y-intercept of the graph.',
    meta: { concepts: ['trade-offs in a linear equation in two variables', 'finding an unknown price', 'interpreting an intercept'], twist: 'After finding k from the trade-off, the student must find the y-intercept, the almonds bought with no oats.', mistakes: ['Stops at the price k = 5 instead of finding the pounds of almonds.', null, 'Divides 60 by the oat price, 2.5, which gives the pounds of oats with no almonds.', 'Uses 2, the pounds of almonds given up, as the price: 60 ÷ 2 = 30.'], review: teacher('10 = 2k gives k = 5; with x = 0, 5y = 60 gives y = 12.') },
    check: () => { const k = (4 * 2.5) / 2, y0 = 60 / k; return near(k, 5) && near(y0, 12) && near(2.5 * 8 + k * 8, 60) && near(2.5 * 12 + k * 6, 60) && near(60 / 2.5, 24) && near(60 / 2, 30); },
  },
  {
    id: 'm-x-lin2-01',
    stem: r`In the $xy$-plane, a line with negative slope passes through the point $(2, k)$, where $k$ is a positive constant, and forms a triangle with the positive $x$-axis and the positive $y$-axis. If the least possible area of such a triangle is 18, what is the value of $k$?`,
    answer: ['9/2', '4.5'],
    steps: [
      r`Let the intercepts be $(a, 0)$ and $(0, b)$. The line is $\dfrac{x}{a} + \dfrac{y}{b} = 1$, and it passes through $(2, k)$: $\dfrac{2}{a} + \dfrac{k}{b} = 1$.`,
      r`The area is $\dfrac{ab}{2}$. The positive numbers $\dfrac{2}{a}$ and $\dfrac{k}{b}$ have a fixed sum of 1, so their product $\dfrac{2k}{ab}$ is greatest when they are equal: $\dfrac{2}{a} = \dfrac{k}{b} = \dfrac{1}{2}$.`,
      r`Making $\dfrac{2k}{ab}$ as large as possible makes $ab$ as small as possible. That happens when $a = 4$ and $b = 2k$, so the least area is $\dfrac{4 \cdot 2k}{2} = 4k$. (The point $(2, k)$ is then the midpoint between the intercepts.)`,
      r`Set $4k = 18$: $k = \dfrac{9}{2} = 4.5$. Check: the intercepts $(4, 0)$ and $(0, 9)$ give area $\dfrac{4 \cdot 9}{2} = 18$, and the line through them passes through $(2, 4.5)$. ✓`,
    ],
    why: [
      r`9: this sets the area of the rectangle with corner $(2, k)$, which is $2k$, equal to 18. The triangle is always larger than that rectangle; its least area is $4k$.`,
      r`2.25: this leaves out the $\frac{1}{2}$ in the triangle area, setting $ab = 8k$ equal to 18.`,
      r`4: this uses the line with slope $-1$, whose intercepts are both $2 + k$; that line does not give the least area.`,
    ],
    strategy: 'Use the midpoint fact: with (2, k) as the midpoint, the intercepts are 4 and 2k, so the least area is 4k. Then solve 4k = 18.',
    desmos: r`Graph $y = \frac{1}{2}\left(2 - \frac{k}{m}\right)(k - 2m)$ for $m < 0$ with a slider for $k$, and adjust $k$ until the least value of the graph is 18; that happens at $k = 4.5$.`,
    meta: { concepts: ['the intercept form of a line', 'the area of a triangle', 'minimizing a product with a fixed sum', 'solving for a constant'], twist: 'After finding the least area, 4k, in terms of k, the student must set it equal to 18.', review: teacher('the intercepts (4, 0) and (0, 9) through (2, 4.5) give area 18, and a numerical search over slopes confirms 18 is the least.') },
    check: () => { const k = 4.5; let best = Infinity; for (let m = -20; m < -0.01; m += 5e-4) best = Math.min(best, 0.5 * (2 - k / m) * (k - 2 * m)); return near(best, 18, 1e-5) && near(0.5 * 4 * 9, 18) && near(2 * 9, 18) && near(8 * 2.25, 18) && near((2 + 4) ** 2 / 2, 18); },
  },
  {
    id: 'm-c-lin2-02',
    stem: r`Line $p$ has the equation $3x + 5y = 10$. Line $q$ has the equation $ax + 3y = c$, where $a$ and $c$ are constants. Line $q$ is perpendicular to line $p$ and passes through the point $(6, 2)$. What is the value of $c$?`,
    answer: ['-24'],
    steps: [
      r`**Slope of $p$.** $5y = -3x + 10$, so the slope is $-\frac{3}{5}$. A perpendicular slope is the negative reciprocal: $\frac{5}{3}$.`,
      r`**Find $a$.** Line $q$ has slope $-\frac{a}{3}$. Set $-\frac{a}{3} = \frac{5}{3}$: $a = -5$.`,
      r`**Find $c$.** Line $q$ is $-5x + 3y = c$ and passes through $(6, 2)$: $c = -5(6) + 3(2) = -30 + 6 = -24$.`,
      r`**Check.** $-5x + 3y = -24$ is $y = \frac{5}{3}x - 8$, and the slopes $-\frac{3}{5}$ and $\frac{5}{3}$ multiply to $-1$. ✓`,
    ],
    why: [
      r`36: this uses $a = 5$, which makes the slope $-\frac{5}{3}$, the reciprocal without the change of sign: $5(6) + 3(2) = 36$.`,
      r`$-5$: this is the value of $a$, not $c$.`,
      r`16.8: this uses the slope of $p$ itself, $-\frac{3}{5}$, so $a = \frac{9}{5}$; that line is parallel to $p$, not perpendicular.`,
    ],
    strategy: 'Get the slope of p, flip it and change its sign, match it to −a/3 to find a, then substitute the point to find c.',
    meta: { concepts: ['perpendicular slopes', 'the slope of a line in standard form with a constant', 'a line through a point'], twist: 'After a is found from the slope condition, the point (6, 2) gives c.', review: teacher('the slope of q is 5/3, so a = −5, and −30 + 6 = −24.') },
    check: () => { const mq = 5 / 3, a = -3 * mq, c = a * 6 + 3 * 2; return near(mq * (-3 / 5), -1) && near(a, -5) && near(c, -24) && near(5 * 6 + 3 * 2, 36) && near((9 / 5) * 6 + 6, 16.8); },
  },
  {
    id: 'm-c-lin2-04',
    stem: r`A bakery sells muffins for $p$ dollars each and loaves of bread for \$8 each. Selling 8 more muffins and 3 fewer loaves would leave the bakery's total sales unchanged. On a day when the bakery sold 30 muffins, its total sales were \$650. How many loaves did the bakery sell that day?`,
    choices: ['$3$', '$70$', '$77.5$', '$81.25$'], answer: 1,
    steps: [
      r`**Balance the change.** 8 more muffins add $8p$ dollars, and 3 fewer loaves remove $3(8) = 24$ dollars. Total sales are unchanged, so $8p = 24$ and $p = 3$.`,
      r`**Write that day's sales.** $3(30) + 8\ell = 650$, where $\ell$ is the number of loaves.`,
      r`**Solve.** $90 + 8\ell = 650$, so $8\ell = 560$ and $\ell = 70$: choice B.`,
    ],
    why: [
      r`$3$ is the price of a muffin, $p$, in dollars, not a number of loaves.`,
      r`Correct. With $p = 3$, the muffins brought in \$90 and the loaves \$560, which is 70 loaves.`,
      r`$77.5$ subtracts the number of muffins, 30, from 650 instead of their sales, $3 \times 30 = 90$ dollars.`,
      r`$81.25$ divides all \$650 by 8, as if no muffins had been sold.`,
    ],
    concept: 'In ax + by = c, a change in one quantity must be balanced by a change in the other worth the same number of dollars.',
    strategy: 'Balance the dollars to find p, then substitute 30 muffins and solve for the loaves.',
    trap: 'Subtracting a count instead of a dollar amount, or stopping once p is found.',
    meta: { concepts: ['trade-offs in a linear equation in two variables', 'finding an unknown price', 'solving a linear equation in context'], twist: 'The muffin price is not given: it must be found from the trade-off before the day’s sales can be solved for the loaves.', mistakes: ['Stops at the muffin price p = 3 instead of finding the loaves.', null, 'Subtracts the number of muffins, 30, instead of their sales, 90 dollars.', 'Divides all 650 dollars by 8, ignoring the muffin sales.'], review: teacher('8p = 24 gives p = 3, and 90 + 8(70) = 650.') },
    check: () => { const p = (3 * 8) / 8, l = (650 - 30 * p) / 8; return near(p, 3) && near(l, 70) && near(8 * p - 3 * 8, 0) && near((650 - 30) / 8, 77.5) && near(650 / 8, 81.25); },
  },
  {
    id: 'm-lin2-n2',
    stem: r`Line $k$ has the equation $3x + by = c$, where $b$ and $c$ are constants. Line $k$ is parallel to the line with equation $3x + 5y = 15$ and passes through the point $(10, -1)$. What is the value of $c$?`,
    answer: ['25'],
    steps: [
      r`**Match the slopes.** The given line has slope $-\dfrac{3}{5}$, and line $k$ has slope $-\dfrac{3}{b}$. Parallel lines have equal slopes, so $b = 5$.`,
      r`**Use the point.** Line $k$ is $3x + 5y = c$. Substitute $(10, -1)$: $c = 3(10) + 5(-1) = 30 - 5 = 25$.`,
      r`**Check.** $3x + 5y = 25$ has slope $-\dfrac{3}{5}$ and a different constant from $3x + 5y = 15$, so the lines are parallel and distinct. ✓`,
    ],
    why: [
      r`15: this is the constant of the given line. A parallel line through a different point has a different constant.`,
      r`35: this makes a sign error, $3(10) + 5(-1) = 30 + 5$.`,
      r`5: this is the value of $b$, not $c$.`,
    ],
    concept: 'Parallel lines have equal slopes. The lines 3x + by = c and 3x + 5y = 15 have the same slope only when b = 5.',
    strategy: 'Match the slopes to find b, then substitute the point to find c.',
    trap: 'Reusing the given line’s constant, or making a sign error with the negative coordinate.',
    meta: { concepts: ['parallel lines in standard form', 'slope with an unknown coefficient', 'a line through a point'], twist: 'b must be found from the parallel condition before the point gives c.', review: teacher('b = 5, and 3(10) + 5(−1) = 25.') },
    check: () => { const b = 5, c = 3 * 10 + b * -1; return near(-3 / b, -3 / 5) && near(c, 25) && c !== 15 && near(3 * 10 + 5, 35); },
  },
  {
    id: 'm-lin2-n3',
    stem: r`A store sells notebooks for \$3 each and binders for $k$ dollars each. Mia spent exactly \$64 on 8 notebooks and 5 binders. Which equation gives the numbers of notebooks, $n$, and binders, $b$, that cost exactly \$64 in total?`,
    choices: ['$8n + 3b = 64$', '$3n + 5b = 64$', '$3n + 40b = 64$', '$3n + 8b = 64$'], answer: 3,
    steps: [
      r`**Find the binder price.** Mia's purchase gives $3(8) + 5k = 64$, so $5k = 40$ and $k = 8$.`,
      r`**Write each cost.** $n$ notebooks cost $3n$ dollars and $b$ binders cost $8b$ dollars.`,
      r`**Total.** $3n + 8b = 64$: choice D. Check with Mia's purchase: $3(8) + 8(5) = 24 + 40 = 64$. ✓`,
    ],
    why: [
      r`This attaches each price to the wrong item: notebooks cost \$3 and binders cost \$8.`,
      r`This uses 5, the number of binders Mia bought, as the price of a binder.`,
      r`This uses 40, the total Mia spent on binders, as the price of one binder.`,
      r`Correct. The binder price is $k = 8$, so the total cost is $3n + 8b = 64$.`,
    ],
    strategy: 'Find the missing price from Mia’s purchase first, then write one term per item.',
    trap: 'Using a count or a total as a price, or matching a price to the wrong item.',
    meta: { concepts: ['finding an unknown price from a purchase', 'writing a linear equation in two variables'], twist: 'The binder price is not given; it must be found from Mia’s purchase before the equation can be written.', mistakes: ['Attaches each price to the wrong item.', 'Uses 5, the number of binders Mia bought, as the binder price.', 'Uses 40, the total spent on binders, as the price of one binder.', null], review: teacher('24 + 5k = 64 gives k = 8, and 3(8) + 8(5) = 64.') },
    check: () => { const k = (64 - 3 * 8) / 5; return near(k, 8) && near(3 * 8 + k * 5, 64) && !near(8 * 8 + 3 * 5, 64) && !near(3 * 8 + 5 * 5, 64) && !near(3 * 8 + 40 * 5, 64); },
  },
  {
    id: 'm-lin2-n6',
    stem: r`In the $xy$-plane, line $\ell$ passes through the points $(-1, 4)$ and $(3, -4)$. The line with equation $y = kx + 7$, where $k$ is a constant, intersects line $\ell$ at a point on the $x$-axis. What is the value of $k$?`,
    choices: ['$-7$', '$-\\dfrac{7}{3}$', '$-2$', '$7$'], answer: 0,
    steps: [
      r`**Find line $\ell$.** Slope $= \dfrac{-4 - 4}{3 - (-1)} = \dfrac{-8}{4} = -2$. Using $(-1, 4)$: $4 = -2(-1) + b$, so $b = 2$ and line $\ell$ is $y = -2x + 2$.`,
      r`**Find where $\ell$ crosses the $x$-axis.** $0 = -2x + 2$ gives $x = 1$, so the lines meet at $(1, 0)$.`,
      r`**Find $k$.** The point $(1, 0)$ is on $y = kx + 7$: $0 = k + 7$, so $k = -7$.`,
    ],
    why: [
      r`Correct. Line $\ell$ crosses the $x$-axis at $(1, 0)$, and $0 = k(1) + 7$ gives $k = -7$.`,
      r`$-\frac{7}{3}$ uses the wrong intercept for $\ell$, $y = -2x + 6$, whose $x$-intercept is 3: $0 = 3k + 7$.`,
      r`$-2$ is the slope of line $\ell$, not the value of $k$.`,
      r`$7$ comes from a sign error in $0 = k + 7$.`,
    ],
    strategy: 'Find line ℓ from the two points, find its x-intercept, then make y = kx + 7 pass through that point.',
    remember: 'A point on the x-axis has y = 0.',
    meta: { concepts: ['a line through two points', 'x-intercepts', 'the intersection of two lines', 'solving for a constant'], twist: 'The intersection point is not given: it is the x-intercept of ℓ, which must be found before k.', mistakes: [null, 'Uses the wrong intercept for ℓ, y = −2x + 6, so its x-intercept is 3 instead of 1.', 'Answers the slope of ℓ instead of k.', 'Makes a sign error solving 0 = k + 7.'], review: teacher('ℓ is y = −2x + 2, which is zero at x = 1, and k + 7 = 0 gives k = −7.') },
    check: () => { const m = (-4 - 4) / 4, b = 4 + m, x0 = -b / m, k = -7 / x0; return near(m, -2) && near(b, 2) && near(x0, 1) && near(k, -7) && near(-7 / (6 / 2), -7 / 3) && near(-2 * -1 + 6, 8); },
  },
  {
    id: 'm-lin2-n9',
    stem: r`A gift card has a value of \$150. The equation $12t + ks = 150$, where $k$ is a constant, represents the numbers of movie tickets, $t$, and snacks, $s$, that use exactly the full value of the card. The graph of the equation in the $ts$-plane, with $t$ on the horizontal axis, crosses the $s$-axis at the point $(0, 25)$. Which statement is the best interpretation of $k$ in this context?`,
    choices: ['Each snack costs \\$25.', 'Each snack costs \\$6.', 'Each ticket costs \\$6.', 'Each snack costs \\$12.50.'], answer: 1,
    steps: [
      r`**Read the intercept.** The point $(0, 25)$ means $t = 0$ and $s = 25$: with no tickets, the card buys exactly 25 snacks.`,
      r`**Find $k$.** Substitute: $12(0) + k(25) = 150$, so $k = 6$.`,
      r`**Interpret.** $k$ multiplies the number of snacks, and $ks$ is the number of dollars spent on snacks, so $k$ is the price of one snack: each snack costs \$6.`,
    ],
    why: [
      r`This reads the intercept 25 as a price; it is the number of snacks the card buys when no tickets are bought.`,
      r`Correct. $25k = 150$ gives $k = 6$, the price of one snack in dollars.`,
      r`$k$ multiplies $s$, the number of snacks, so it is the price of a snack, not of a ticket; tickets cost \$12.`,
      r`This divides 150 by 12, the ticket price, instead of by the 25 snacks.`,
    ],
    concept: 'In a total-cost equation, each coefficient is the price of the item it multiplies. An intercept is a purchase of only one kind of item.',
    strategy: 'Use the intercept (0, 25) to find k, then interpret k by what it multiplies.',
    trap: 'Reading an intercept as a price, or attaching a price to the wrong item.',
    meta: { concepts: ['intercepts of a linear equation in two variables', 'solving for a constant', 'interpreting a coefficient in context'], twist: 'k is found from the intercept and then interpreted as a price.', mistakes: ['Reads the intercept 25 as the snack price instead of the number of snacks.', null, 'Attaches k to tickets instead of snacks.', 'Divides 150 by the ticket price, 12, instead of by 25 snacks.'], review: teacher('25k = 150 gives k = 6; 12(5) + 6(15) = 150 is another purchase that uses the card exactly.') },
    check: () => { const k = 150 / 25; return near(k, 6) && near(12 * 0 + k * 25, 150) && near(12 * 5 + k * 15, 150) && near(150 / 12, 12.5); },
  },
  {
    id: 'm-lin2-n10',
    stem: r`In the $xy$-plane, line $m$ has equation $2x + 5y = c$, where $c$ is a positive constant. Line $\ell$ is perpendicular to line $m$, and the two lines intersect at the $x$-intercept of line $m$. If the $y$-intercept of line $\ell$ is $(0, -12.5)$, what is the value of $c$?`,
    answer: ['10'],
    steps: [
      r`**Find the $x$-intercept of $m$.** Set $y = 0$: $2x = c$, so the lines meet at $\left(\dfrac{c}{2}, 0\right)$.`,
      r`**Slope of $\ell$.** Line $m$ has slope $-\dfrac{2}{5}$, so the perpendicular slope is $\dfrac{5}{2}$.`,
      r`**Write the $y$-intercept of $\ell$ in terms of $c$.** Through $\left(\dfrac{c}{2}, 0\right)$ with slope $\dfrac{5}{2}$: $0 = \dfrac{5}{2} \cdot \dfrac{c}{2} + b$, so $b = -\dfrac{5c}{4}$.`,
      r`**Solve.** $-\dfrac{5c}{4} = -12.5$, so $c = 10$. Check: $m$ is $2x + 5y = 10$ with $x$-intercept 5, and $\ell$ through $(5, 0)$ with slope $\dfrac{5}{2}$ has $y$-intercept $-12.5$. ✓`,
    ],
    why: [
      r`5: this is the $x$-intercept of $m$, $\frac{c}{2}$, not $c$.`,
      r`$-10$: this uses the slope $-\frac{5}{2}$ (the reciprocal without the change of sign), which gives $b = \frac{5c}{4}$; also, $c$ must be positive.`,
      r`$-62.5$: this uses the parallel slope $-\frac{2}{5}$, which gives $b = \frac{c}{5}$.`,
    ],
    strategy: 'Write the shared point and the y-intercept of ℓ in terms of c, then set that y-intercept equal to −12.5.',
    meta: { concepts: ['x-intercepts of a line in standard form', 'perpendicular slopes', 'a line through a point', 'solving for a constant'], twist: 'Everything stays in terms of c until the y-intercept of ℓ is set equal to −12.5.', review: teacher('c = 10: m meets the x-axis at (5, 0), and ℓ is y = 2.5x − 12.5.') },
    check: () => { const s = 5 / 2, c = -12.5 / -(s / 2); return near(c, 10) && near(s * (-2 / 5), -1) && near(0 - s * (c / 2), -12.5) && near(-12.5 / (s / 2), -10) && near(-12.5 * 5, -62.5); },
  },
  {
    id: 'm-lin2-n11',
    stem: r`In the $xy$-plane, the line $y = -\tfrac{3}{4}x + k$, where $k$ is a constant, passes through the point $(4, 6)$. Which point lies on both this line and the $x$-axis?`,
    steps: [
      r`**Find $k$.** Substitute $(4, 6)$: $6 = -\dfrac{3}{4}(4) + k = -3 + k$, so $k = 9$.`,
      r`**Points on the $x$-axis have $y = 0$.** Set $0 = -\dfrac{3}{4}x + 9$.`,
      r`**Solve.** $\dfrac{3}{4}x = 9$, so $x = 9 \times \dfrac{4}{3} = 12$. The point is $(12, 0)$: choice C.`,
    ],
    why: [
      r`$(0, 9)$ is the $y$-intercept of the line; it lies on the $y$-axis, not the $x$-axis.`,
      r`$(9, 0)$ uses the $y$-intercept value, 9, as the $x$-intercept.`,
      r`Correct. $k = 9$, and $-\tfrac{3}{4}(12) + 9 = 0$.`,
      r`$(-12, 0)$ has the wrong sign: $-\tfrac{3}{4}(-12) + 9 = 18$, not 0.`,
    ],
    concept: 'A point on a line fixes an unknown intercept. Points on the x-axis have y = 0.',
    strategy: 'Substitute the point to find k, then set y = 0 and solve for x.',
    meta: { concepts: ['finding a constant from a point', 'x-intercepts'], twist: 'After finding k from the point (4, 6), the student must find where the line meets the x-axis.', mistakes: ['Answers the y-intercept, which lies on the y-axis.', 'Uses the y-intercept value 9 as the x-intercept.', null, 'Makes a sign error solving 0 = −(3/4)x + 9.'], review: teacher('k = 9, and y = −0.75x + 9 is zero at x = 12.') },
    check: () => { const k = 6 + 0.75 * 4; return near(k, 9) && near(-0.75 * 12 + k, 0) && !near(-0.75 * 9 + k, 0) && near(-0.75 * -12 + k, 18); },
  },
  {
    id: 'm-lin2-n13',
    stem: r`In the $xy$-plane, a line passes through the points $(-3, k)$ and $(5, 2k - 3)$, where $k$ is a constant. If the line is parallel to the $x$-axis, which equation defines the line?`,
    choices: ['$y = 3$', '$x = 3$', '$y = -3$', '$y = 6$'], answer: 0,
    steps: [
      r`**Parallel to the $x$-axis means horizontal.** A horizontal line has slope 0, so every point on it has the same $y$-coordinate.`,
      r`**Set the $y$-coordinates equal.** $k = 2k - 3$, so $k = 3$.`,
      r`**Write the equation.** Both points have $y = 3$: $(-3, 3)$ and $(5, 3)$. The line is $y = 3$: choice A.`,
    ],
    why: [
      r`Correct. $k = 3$, and both points have $y$-coordinate 3.`,
      r`$x = 3$ is a vertical line, which is parallel to the $y$-axis, not the $x$-axis.`,
      r`$y = -3$ comes from a sign error in $k = 2k - 3$.`,
      r`$y = 6$ uses $2k$ as the $y$-coordinate, leaving out the $-3$ in $2k - 3$.`,
    ],
    concept: 'A line parallel to the x-axis is horizontal: every point on it has the same y-coordinate, and its equation is y = c.',
    strategy: 'Set the two y-coordinates equal to find k, then write y = k.',
    meta: { concepts: ['horizontal lines (slope 0)', 'equal y-coordinates', 'solving for a constant'], twist: 'After finding k, the student must write the line as y = k.', mistakes: [null, 'Confuses a line parallel to the x-axis with a vertical line.', 'Makes a sign error solving k = 2k − 3.', 'Uses 2k as the y-coordinate, leaving out the −3.'], review: teacher('k = 2k − 3 gives k = 3, and (−3, 3) and (5, 3) lie on y = 3.') },
    check: () => { const k = 3; return k === 2 * k - 3 && near((2 * k - 3 - k) / (5 - -3), 0) && -3 !== 2 * -3 - 3 && 2 * k === 6; },
  },
  {
    id: 'm-lin2-n14',
    stem: r`In the $xy$-plane, a line passes through the points $(2, 5)$ and $(8, 2)$. The line's $x$-intercept is $k$ times its $y$-intercept, where $k$ is a constant. What is the value of $k$?`,
    answer: ['2'],
    steps: [
      r`**Find the slope.** $\dfrac{2 - 5}{8 - 2} = \dfrac{-3}{6} = -\dfrac{1}{2}$.`,
      r`**Find the $y$-intercept.** $5 = -\dfrac{1}{2}(2) + b$, so $b = 6$ and the line is $y = -\dfrac{1}{2}x + 6$.`,
      r`**Find the $x$-intercept.** $0 = -\dfrac{1}{2}x + 6$ gives $x = 12$.`,
      r`**Compare.** $12 = k \cdot 6$, so $k = 2$.`,
    ],
    why: [
      r`$\frac{1}{2}$: this divides the $y$-intercept by the $x$-intercept, $\frac{6}{12}$, the ratio upside down.`,
      r`12: this is the $x$-intercept itself, not the ratio of the intercepts.`,
      r`6: this is the $y$-intercept, not $k$.`,
    ],
    concept: 'The x-intercept is where y = 0 and the y-intercept is where x = 0. For y = mx + b, the x-intercept is −b/m.',
    strategy: 'Find the line from the two points, find both intercepts, then divide.',
    trap: 'Dividing the intercepts in the wrong order.',
    remember: 'x-intercept = k × y-intercept means k = (x-intercept) ÷ (y-intercept).',
    meta: { concepts: ['a line through two points', 'x- and y-intercepts', 'a ratio given by a constant'], twist: 'After both intercepts are found, the student must turn "k times" into k = 12 ÷ 6.', review: teacher('y = −x/2 + 6 has intercepts 12 and 6, and 12 = 2 × 6.') },
    check: () => { const m = (2 - 5) / (8 - 2), b = 5 - 2 * m, xi = -b / m; return near(m, -0.5) && near(b, 6) && near(xi, 12) && near(xi / b, 2) && near(b / xi, 0.5) && near(m * 8 + b, 2); },
  },
  {
    id: 'm-lin2-n17',
    stem: r`In the $xy$-plane, a line passes through the origin and the point $(k, 6)$, where $k$ is a constant. If this line is perpendicular to the line $y = -\tfrac{2}{3}x + 1$, what is the value of $k$?`,
    choices: ['$-9$', '$-4$', '$4$', '$9$'], answer: 2,
    steps: [
      r`**Slope of the given line.** $y = -\dfrac{2}{3}x + 1$ has slope $-\dfrac{2}{3}$.`,
      r`**Perpendicular slope.** Flip the fraction and change the sign: $\dfrac{3}{2}$.`,
      r`**Use the two points.** The line through $(0, 0)$ and $(k, 6)$ has slope $\dfrac{6}{k}$, so $\dfrac{6}{k} = \dfrac{3}{2}$ and $k = 4$.`,
    ],
    why: [
      r`$-9$ uses the slope of the given line, $-\frac{2}{3}$, which makes the lines parallel, not perpendicular.`,
      r`$-4$ flips the slope to $-\frac{3}{2}$ but keeps the negative sign.`,
      r`Correct. The perpendicular slope is $\frac{3}{2}$, and $\frac{6}{4} = \frac{3}{2}$.`,
      r`$9$ changes the sign to $\frac{2}{3}$ but does not take the reciprocal.`,
    ],
    strategy: 'Flip the fraction and change the sign, then set the slope from the origin to (k, 6) equal to it.',
    meta: { concepts: ['perpendicular slopes', 'slope through the origin', 'solving for a coordinate'], twist: 'After finding the perpendicular slope, the student must use it to find the missing coordinate k.', mistakes: ['Uses the given slope, −2/3, which makes the lines parallel.', 'Flips the slope to −3/2 but keeps the negative sign.', null, 'Changes the sign to 2/3 but does not flip the fraction.'], review: teacher('a slope of 3/2 from (0, 0) reaches y = 6 at x = 4.') },
    check: () => { const m = 3 / 2, k = 6 / m; return near(m * (-2 / 3), -1) && near(k, 4) && near(6 / (-2 / 3), -9) && near(6 / (-3 / 2), -4) && near(6 / (2 / 3), 9); },
  },
  {
    id: 'm-lin2-n20',
    stem: r`In the $xy$-plane, the line with equation $ax - 5y = c$, where $a$ and $c$ are constants, is parallel to the line $2x - 5y = 7$ and passes through the point $(3, -1)$. What is the value of $a + c$?`,
    choices: ['$3$', '$9$', '$11$', '$13$'], answer: 3,
    steps: [
      r`**Match the slopes.** The given line has slope $\dfrac{2}{5}$, and $ax - 5y = c$ has slope $\dfrac{a}{5}$. Parallel lines have equal slopes, so $a = 2$.`,
      r`**Use the point.** $c = 2(3) - 5(-1) = 6 + 5 = 11$.`,
      r`**Answer what is asked.** $a + c = 2 + 11 = 13$: choice D.`,
    ],
    why: [
      r`$3$ comes from a sign error, $2(3) - 5(-1) = 6 - 5 = 1$, so $c = 1$ and $a + c = 3$.`,
      r`$9$ uses the constant of the given line, 7, as $c$: $2 + 7 = 9$. The new line passes through $(3, -1)$, so its constant is 11.`,
      r`$11$ is the value of $c$ alone, not $a + c$.`,
      r`Correct. $a = 2$ and $c = 11$, so $a + c = 13$.`,
    ],
    strategy: 'Match the x-coefficient to make the slopes equal, substitute the point to find c, then add.',
    trap: 'Reusing the given line’s constant, or stopping at c.',
    meta: { concepts: ['parallel lines in standard form', 'a line through a point', 'a sum of constants'], twist: 'After finding a and c, the question asks for a + c.', mistakes: ['Makes a sign error with −5(−1), so c = 1 and a + c = 3.', 'Uses the given line’s constant, 7, as c.', 'Answers c alone instead of a + c.', null], review: teacher('a = 2 and c = 6 + 5 = 11, so a + c = 13.') },
    check: () => { const a = 2, c = a * 3 - 5 * -1; return near(a / 5, 2 / 5) && near(c, 11) && near(a + c, 13) && near(a + (6 - 5), 3) && near(a + 7, 9); },
  },
  {
    id: 'm-lin2-n21',
    stem: r`A store sells notebooks for \$3.00 each and pens for $p$ dollars each. One customer bought 6 notebooks and 10 pens for exactly \$33. A second customer spent exactly \$45 and bought 4 times as many pens as notebooks. How many notebooks did the second customer buy?`,
    answer: ['5'],
    steps: [
      r`**Find the pen price.** $3(6) + 10p = 33$, so $10p = 15$ and $p = 1.5$.`,
      r`**Use one variable.** Let $n$ be the second customer's notebooks; then there are $4n$ pens.`,
      r`**Write the cost equation.** $3n + 1.5(4n) = 45$, so $3n + 6n = 45$ and $9n = 45$.`,
      r`**Solve and check.** $n = 5$: 5 notebooks (\$15) and 20 pens (\$30) cost \$45. ✓`,
    ],
    why: [
      r`20: this is the number of pens, $4n$, not notebooks.`,
      r`15: this divides 45 by 3, as if the second customer bought only notebooks.`,
      r`1.5: this is the price of a pen, $p$, not a number of notebooks.`,
    ],
    concept: 'Find the unknown price from one purchase, then translate the second purchase into one equation in one variable.',
    strategy: 'Find p from the first customer, then write the pens as 4n.',
    meta: { concepts: ['finding an unknown price from a purchase', 'writing one quantity in terms of another', 'solving a linear equation'], twist: 'p must be found from the first customer before the second customer’s equation can be solved.', review: teacher('p = 1.5, and 3(5) + 1.5(20) = 45.') },
    check: () => { const p = (33 - 18) / 10, n = 45 / (3 + 4 * p); return near(p, 1.5) && near(n, 5) && near(3 * n + p * 4 * n, 45) && near(4 * n, 20) && near(45 / 3, 15); },
  },
  {
    id: 'm-lin2-n23',
    stem: r`In the $xy$-plane, line $\ell$ has equation $ax + 2y = c$, where $a$ and $c$ are constants. Line $\ell$ is perpendicular to the graph of $4x - 6y = 9$ and passes through the point $(2, 5)$. Line $\ell$ intersects the $x$-axis at the point $(r, 0)$. What is the value of $r$?`,
    steps: [
      r`**Slope of the given line.** $4x - 6y = 9$ gives $y = \dfrac{2}{3}x - \dfrac{3}{2}$, so its slope is $\dfrac{2}{3}$ and a perpendicular slope is $-\dfrac{3}{2}$.`,
      r`**Find $a$.** Line $\ell$ has slope $-\dfrac{a}{2}$. Set $-\dfrac{a}{2} = -\dfrac{3}{2}$: $a = 3$.`,
      r`**Find $c$.** Line $\ell$ passes through $(2, 5)$: $c = 3(2) + 2(5) = 16$, so $\ell$ is $3x + 2y = 16$.`,
      r`**Find the $x$-intercept.** Set $y = 0$: $3x = 16$, so $r = \dfrac{16}{3} \approx 5.333$.`,
    ],
    why: [
      r`16: this is the value of $c$, not the $x$-intercept. Set $y = 0$ and divide by $a = 3$.`,
      r`$\frac{19}{2}$: this uses the slope $-\frac{2}{3}$, negating the given slope without taking its reciprocal.`,
      r`$-\frac{11}{2}$: this uses the parallel slope $\frac{2}{3}$ instead of the perpendicular slope.`,
    ],
    strategy: 'Read the given slope, take its negative reciprocal, match it to −a/2, use the point to find c, then set y = 0.',
    meta: { concepts: ['perpendicular slopes', 'the slope of a standard-form line with a constant', 'a line through a point', 'x-intercepts'], twist: 'After finding a and c, the student must set y = 0 to find the x-intercept.', review: teacher('a = 3 and c = 16; 3x + 2y = 16 meets the x-axis at 16/3.') },
    check: () => { const mp = -3 / 2, a = -2 * mp, c = a * 2 + 2 * 5, r0 = c / a; return near(mp * (2 / 3), -1) && near(a, 3) && near(c, 16) && near(r0, 16 / 3) && near(((4 / 3) * 2 + 10) / (4 / 3), 9.5) && near(((-4 / 3) * 2 + 10) / (-4 / 3), -5.5); },
  },
  {
    id: 'm-lin2-n25',
    stem: r`A jar contains only quarters and dimes with a total value of \$30, so $0.25q + 0.10d = 30$, where $q$ is the number of quarters and $d$ is the number of dimes. If 50 dimes are added to the jar and $k$ quarters are removed, the total value stays the same. After this change, the jar has 5 times as many dimes as quarters. How many quarters were in the jar before the change?`,
    answer: ['60'],
    steps: [
      r`**Find $k$.** The 50 added dimes are worth $50(0.10) = 5$ dollars, so the removed quarters are worth 5 dollars: $0.25k = 5$, and $k = 20$.`,
      r`**Use the new ratio.** After the change, say the jar holds $Q$ quarters and $5Q$ dimes. The value is still 30 dollars: $0.25Q + 0.10(5Q) = 30$, so $0.75Q = 30$ and $Q = 40$.`,
      r`**Undo the change.** 20 quarters were removed, so before the change the jar held $40 + 20 = 60$ quarters.`,
      r`**Check.** Before: 60 quarters and $200 - 50 = 150$ dimes, worth $15 + 15 = 30$ dollars. ✓`,
    ],
    why: [
      r`40: this is the number of quarters after the change. The 20 removed quarters must be added back.`,
      r`20: this is $k$, the number of quarters removed, not the number in the jar.`,
      r`150: this is the number of dimes before the change, not quarters.`,
    ],
    strategy: 'Convert the change to dollars to find k, use the 5-to-1 ratio after the change, then undo the change.',
    trap: 'Trading coins one for one, or answering with the count after the change.',
    meta: { concepts: ['trade-offs at a fixed total value', 'solving for a constant', 'a ratio condition'], twist: 'After finding k and the count after the change, the student must add the removed quarters back.', review: teacher('k = 20; after: 40 quarters and 200 dimes (10 + 20 = 30 dollars); before: 60 and 150 (15 + 15 = 30 dollars).') },
    check: () => { const k = (50 * 0.1) / 0.25, Q = 30 / (0.25 + 0.1 * 5), q0 = Q + k, d0 = 5 * Q - 50; return near(k, 20) && near(Q, 40) && near(q0, 60) && near(0.25 * q0 + 0.1 * d0, 30) && near(d0, 150); },
  },
  {
    id: 'm-lin2-n26',
    stem: r`Gym A charges a one-time membership fee plus a fixed monthly fee. A 4-month membership at Gym A costs a total of 210 dollars, and a 10-month membership costs a total of 435 dollars. Gym B charges no one-time fee and $k$ dollars per month. If a 12-month membership costs the same at both gyms, what is the value of $k$?`,
    choices: ['$37.5$', '$42.5$', '$43.5$', '$52.5$'], answer: 1,
    steps: [
      r`**Gym A's monthly fee.** From 4 to 10 months the total rises $435 - 210 = 225$ dollars over 6 months: $225 \div 6 = 37.5$ dollars per month.`,
      r`**Gym A's one-time fee.** $210 - 4(37.5) = 210 - 150 = 60$ dollars, so Gym A costs $37.5m + 60$ dollars for $m$ months.`,
      r`**Cost of 12 months at Gym A.** $37.5(12) + 60 = 450 + 60 = 510$ dollars.`,
      r`**Solve for $k$.** $12k = 510$, so $k = 42.5$: choice B.`,
    ],
    why: [
      r`$37.5$ is Gym A's monthly fee. Gym B has no one-time fee, so its monthly fee must be higher to match.`,
      r`Correct. Gym A costs 510 dollars for 12 months, and $510 \div 12 = 42.5$.`,
      r`$43.5$ divides the 10-month total by 10, which spreads Gym A's one-time fee over 10 months instead of 12.`,
      r`$52.5$ divides the 4-month total by 4, which spreads Gym A's one-time fee over only 4 months.`,
    ],
    strategy: 'Build Gym A’s model from the two totals, find its 12-month cost, then divide by 12.',
    trap: 'Dividing a total by its number of months, which spreads the one-time fee over the wrong number of months.',
    meta: { concepts: ['a linear model from two data points', 'evaluating a model', 'an equal-cost condition'], twist: 'Gym A’s model must be built and evaluated at 12 months before k can be found.', mistakes: ['Copies Gym A’s monthly fee instead of matching the 12-month totals.', null, 'Uses the 10-month average, 435 ÷ 10, instead of the 12-month total.', 'Uses the 4-month average, 210 ÷ 4, instead of the 12-month total.'], review: teacher('Gym A costs 37.5m + 60, so 510 dollars for 12 months, and 12(42.5) = 510.') },
    check: () => { const rate = (435 - 210) / 6, fee = 210 - 4 * rate, k = (rate * 12 + fee) / 12; return near(rate, 37.5) && near(fee, 60) && near(k, 42.5) && near(435 / 10, 43.5) && near(210 / 4, 52.5); },
  },
];
