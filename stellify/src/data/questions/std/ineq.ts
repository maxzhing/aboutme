/**
 * Linear inequalities (ineq), brought to the Stellify question standard as patches (same ids).
 * Medium questions keep their content, with the mistake behind each wrong choice, a review and an independent check
 * recorded. Hard tiers that used only numbers, used a letter only as the variable of a word problem, or used a letter
 * only to name the answer (such as "the point (a, b) is a solution; what is the greatest a?"), were rebuilt around a
 * constant that must be found from a condition, with an extra final step. Hard tiers that already worked with a
 * constant keep their content and record their topics and twist. Every `check` recomputes the answer from scratch and,
 * where it can, confirms that each wrong choice or common wrong answer is what its recorded mistake produces.
 */
import type { RawQuestion } from '@/lib/types';
import { ints, near, r } from '../kit';

type Patch = Partial<RawQuestion> & { id: string };
const REVIEWED = '2026-12-03';
const teacher = (s: string) => ({ teacher: `AI teacher pass (Stellify): ${s}`, bias: 'AI bias and clarity pass (Stellify): neutral everyday or school context, no regional, cultural or income assumptions, plain wording with no double negatives.', date: REVIEWED });
/** Sorted list of the integers in [-200, 200] that pass a test. */
const solutions = (ok: (x: number) => boolean) => ints(-200, 200).filter(ok);
const sameList = (a: number[], b: number[]) => a.length === b.length && a.every((v, i) => v === b[i]);
/** Does `ok` agree with `model` at every quarter step in [-50, 50]? */
const sameSet = (ok: (x: number) => boolean, model: (x: number) => boolean) => ints(-200, 200).every((i) => ok(i / 4) === model(i / 4));

export const INEQ_STD: Patch[] = [
  // ---- medium: content kept, evidence recorded ----
  {
    id: 'm-ineq-01',
    meta: { mistakes: ['Reverses the inequality symbol even though it divides by a positive 5.', 'Makes a sign error with the constants, giving a boundary of −4 instead of 4.', null, 'Makes the sign error with the constants and also reverses the symbol.'], review: teacher('−3x + 12 ≥ 2x − 8 gives 20 ≥ 5x, so x ≤ 4; x = 0 works and x = 5 does not.') },
  },
  { id: 'm-ineq-02', meta: { review: teacher('310 + 68(30) = 2,350 ≤ 2,400 and 310 + 68(31) = 2,418 > 2,400.') } },
  {
    id: 'm-c-ineq-01',
    meta: { mistakes: [null, 'Counts one box too many, which goes over the limit by 35 kilograms.', "Divides 1,200 by 35 without subtracting the driver's 80 kilograms.", 'Answers the weight available for boxes instead of the number of boxes.'], review: teacher('80 + 35(32) = 1,200 exactly, and 33 boxes give 1,235.') },
  },
  {
    id: 'm-ineq-n1',
    meta: { mistakes: ['Divides by −3 but forgets to reverse the inequality symbol.', 'Drops the negative sign of the boundary while still reversing the symbol.', 'Divides by 3 instead of −3, which drops both the sign and the reversal.', null], review: teacher('5 − 3x ≤ 20 gives −3x ≤ 15, so x ≥ −5; x = 0 works and x = −6 does not.') },
  },
  {
    id: 'm-ineq-n8',
    meta: { mistakes: [null, 'Includes the boundary value 6, which makes both sides equal, though the inequality is strict.', 'Reverses the solution and picks a value less than 6.', 'Makes a sign error when collecting terms, getting a boundary of −6 instead of 6.'], review: teacher('4x − 7 > 2x + 5 gives x > 6; x = 7 gives 21 > 19.') },
  },
  {
    id: 'm-ineq-n12',
    why: [
      r`Substituting gives $0 \ge 2(0) + 1 = 1$, which is false, so the origin lies below the boundary line.`,
      r`Substituting gives $4 \ge 2(2) + 1 = 5$, which is false; the point is one unit below the line.`,
      r`Substituting gives $6 \ge 2(3) + 1 = 7$, which is false; the point is one unit below the line.`,
      r`Correct. Substituting gives $4 \ge 2(1) + 1 = 3$, which is true, so the point is above the line.`,
    ],
    meta: { mistakes: ['Reverses the inequality, testing y ≤ 2x + 1, which the origin satisfies.', 'Forgets the + 1 and compares 4 with 2(2) = 4.', 'Forgets the + 1 and compares 6 with 2(3) = 6.', null], review: teacher('only (1, 4) gives a true statement: 4 ≥ 3; the others give 0 ≥ 1, 4 ≥ 5 and 6 ≥ 7.') },
  },

  // ---- hard tiers: content kept, topics and twist recorded ----
  {
    id: 'm-ineq-08',
    meta: { concepts: ['solving an inequality with a constant coefficient', 'when dividing reverses the symbol', 'the sign of an expression with a constant'], twist: 'After writing (a − 2)x > 6, the student must decide for which a the division by a − 2 reverses the symbol.', mistakes: ['Reverses the condition, flipping the symbol when a − 2 is positive instead of negative.', null, 'Makes a sign error, solving a + 2 > 0 instead of a − 2 < 0.', 'Assumes the constant a itself must be negative, instead of a − 2.'], review: teacher('a = 1 gives x < −6, a = 3 gives x > 6, and a = 2 leaves 3 > 9, which has no solution.') },
  },
  {
    id: 'm-ineq-n4',
    meta: { concepts: ['testing points in a system of inequalities', 'solving for a constant from conditions', 'combining inequalities into an interval'], twist: 'The two point conditions give k ≥ 6 and k < 7, which must be combined before testing the choices.', mistakes: ['Uses only the non-solution condition, k < 7, and ignores that (2, 4) must be a solution.', 'Treats the boundary as excluded, forgetting that ≤ makes (3, 4) a solution when k = 7.', 'Uses only the solution condition, k ≥ 6, and ignores that (3, 4) must fail.', null], review: teacher('k = 6.5: 4 ≤ 4.5 holds for (2, 4) and 4 ≤ 3.5 fails for (3, 4).') },
  },
  {
    id: 'm-ineq-n10',
    meta: { concepts: ['solving an inequality with a constant', 'dividing by a negative number', 'matching a solution set to find a constant'], twist: 'After solving to x ≥ −4 − 2c, the student must match the boundary to −10 and solve for c.', mistakes: ['Drops the negative sign of the boundary, setting −4 − 2c equal to 10.', 'Forgets to flip the sign of 2c when dividing by −1, getting x ≥ −4 + 2c.', null, 'Adds 10 and 4 and halves, ignoring the sign of the 4.'], review: teacher('c = 3: 2x − 6 ≤ 3x + 4 gives x ≥ −10.') },
  },
  {
    id: 'm-ineq-n15',
    meta: { concepts: ['absolute value inequalities as compound inequalities', 'matching endpoints to find constants', 'solving a system of two equations'], twist: 'After writing the endpoints as (a − b)/2 and (a + b)/2, the student must report a + b, not an endpoint.', review: teacher('a = 4 and b = 10: |2x − 4| ≤ 10 gives −3 ≤ x ≤ 7, and a + b = 14.') },
  },
  {
    id: 'm-ineq-n17',
    meta: { concepts: ['testing points in a system of inequalities', 'solving for a constant from conditions', 'strict and non-strict boundaries'], twist: 'The two point conditions give k ≤ −1 and k > −7, which must be combined before testing the choices.', mistakes: ['Uses only the condition from (2, 3) and forgets that (4, 1) must fail.', 'Treats (2, 3) as needing only the second inequality, forgetting to check 3 ≥ 4 + k.', null, 'Reverses the solution condition, writing k ≥ −1 instead of k ≤ −1.'], review: teacher('k = −4: 3 ≥ 0 holds for (2, 3) and 1 ≥ 4 fails for (4, 1).') },
  },
  {
    id: 'm-ineq-n20',
    meta: { concepts: ['testing points in a system of inequalities', 'solving for a constant from conditions', 'strict and non-strict boundaries'], twist: 'The two point conditions give k > 2 and k ≤ 5, which must be combined before testing the choices.', mistakes: [null, 'Treats the strict boundary as included, accepting k = 2 from 1 > 3 − k.', 'Uses only the solution condition, k > 2, and ignores that (3, −2) must fail.', 'Reverses the condition from (3, 1), writing k < 2 instead of k > 2.'], review: teacher('k = 4: 1 > −1 holds for (3, 1) and −2 > −1 fails for (3, −2).') },
  },

  // ---- hard tiers: rebuilt around a constant ----
  {
    id: 'm-ineq-03',
    stem: r`In the inequality $-7 < 3 - 2x \le k$, $k$ is a constant. The least value of $x$ that satisfies the inequality is $-3$. Which of the following describes all values of $x$ that satisfy the inequality?`,
    choices: [r`$-5 < x \le 3$`, r`$-3 < x \le 5$`, r`$3 \le x < 5$`, r`$-3 \le x < 5$`], answer: 3,
    steps: [
      r`**Find $k$ from the least solution.** $3 - 2x \le k$ gives $-2x \le k - 3$. Dividing by $-2$ reverses the symbol: $x \ge \dfrac{3 - k}{2}$. The least solution is $-3$, so $\dfrac{3 - k}{2} = -3$ and $k = 9$.`,
      r`**Solve the whole inequality.** $-7 < 3 - 2x \le 9$. Subtract 3: $-10 < -2x \le 6$. Divide by $-2$ and reverse both symbols: $5 > x \ge -3$.`,
      r`**Rewrite in increasing order.** $-3 \le x < 5$: $-3$ is included (it came from $\le$) and 5 is excluded (it came from $<$).`,
      r`**Check the ends.** $x = -3$ gives $3 + 6 = 9 \le 9$. ✓ $x = 5$ gives $3 - 10 = -7$, and $-7 < -7$ is false, so 5 is excluded. Choice D.`,
    ],
    why: [
      r`This divides by $2$ instead of $-2$ in the last step, which gives both endpoints the wrong signs. Test $x = -4$: $3 + 8 = 11$, which is not $\le 9$.`,
      r`The endpoints are right but the inclusion is swapped. At $x = 5$, $3 - 10 = -7$, and $-7 < -7$ is false, so 5 is not included.`,
      r`This comes from writing the least solution as $\frac{k - 3}{2}$, a sign slip that gives $k = -3$; then the least solution would be 3, not $-3$.`,
      r`Correct. With $k = 9$, the inequality becomes $-7 < 3 - 2x \le 9$, which is $-3 \le x < 5$.`,
    ],
    strategy: 'Find k from the endpoint you are told about, then solve all three parts, flipping both symbols when you divide by −2. Test each endpoint to decide which is included.',
    meta: { concepts: ['compound inequalities', 'dividing by a negative number', 'finding a constant from an endpoint'], twist: 'After finding k = 9 from the least solution, the student must solve the other half and decide which endpoint is included.', mistakes: ['Divides by 2 instead of −2 in the last step, which gives both endpoints the wrong signs.', 'Flips both symbols but attaches the "or equal to" to the wrong endpoint.', 'Writes the least solution as (k − 3)/2 instead of (3 − k)/2, a sign slip that gives k = −3.', null], review: teacher('(3 − k)/2 = −3 gives k = 9, and −7 < 3 − 2x ≤ 9 is −3 ≤ x < 5; with k = −3 the set is 3 ≤ x < 5.') },
    check: () => {
      const k = 3 - 2 * -3;
      const ok = (kk: number) => (x: number) => -7 < 3 - 2 * x && 3 - 2 * x <= kk;
      return k === 9 && sameSet(ok(9), (x) => -3 <= x && x < 5) && sameSet(ok(-3), (x) => 3 <= x && x < 5) && !ok(9)(-3.25) && ok(9)(-3)
        && sameSet((x) => -10 < 2 * x && 2 * x <= 6, (x) => -5 < x && x <= 3);
    },
  },
  {
    id: 'm-ineq-04',
    stem: r`$$y > 2x - 1$$ $$y \le -x + k$$ In the given system of inequalities, $k$ is a constant. The point $(4, 4)$ lies on the boundary line of the second inequality. Which of the following ordered pairs $(x, y)$ is a solution to the system?`,
    choices: [r`$(2, 6)$`, r`$(3, 5)$`, r`$(4, 3)$`, r`$(-1, 10)$`], answer: 0,
    steps: [
      r`**Find $k$.** The boundary line of the second inequality is $y = -x + k$. It passes through $(4, 4)$: $4 = -4 + k$, so $k = 8$.`,
      r`**Test each point in both inequalities.** $(3, 5)$: $5 > 5$ is false. $(4, 3)$: $3 > 7$ is false. $(-1, 10)$: $10 > -3$ is true, but $10 \le 9$ is false.`,
      r`**The solution.** $(2, 6)$: $6 > 3$ is true, and $6 \le -2 + 8 = 6$ is true. It lies on the boundary of the second inequality, which is allowed because that inequality is $\le$. Choice A.`,
    ],
    why: [
      r`Correct. With $k = 8$, $6 > 2(2) - 1 = 3$ and $6 \le -2 + 8 = 6$; the second boundary is included because the symbol is $\le$.`,
      r`$(3, 5)$ lies exactly on the line $y = 2x - 1$. Because the first inequality is strict ($>$), points on that boundary are not solutions.`,
      r`$(4, 3)$ satisfies the second inequality, $3 \le 4$, but fails the first: $3$ is not greater than $2(4) - 1 = 7$.`,
      r`$(-1, 10)$ satisfies the first inequality but fails the second: with $k = 8$, $10$ is not $\le -(-1) + 8 = 9$.`,
    ],
    strategy: 'Find k from the point on the boundary line first. Then plug each choice into both inequalities, paying attention to points that land exactly on a boundary.',
    desmos: r`Type $y > 2x - 1$ and $y \le -x + 8$; the solution region is where the shading overlaps. Plot each choice as a point to see which is inside.`,
    meta: { concepts: ['finding a constant from a point on a line', 'systems of inequalities', 'strict and non-strict boundaries'], twist: 'After finding k = 8 from the boundary point, the student must test each choice in both inequalities, including the boundaries.', mistakes: [null, 'Treats the strict boundary of y > 2x − 1 as included, accepting a point on that line.', 'Checks only the second inequality and ignores the first, where 3 > 7 is false.', 'Checks only the first inequality and ignores the second, where 10 ≤ 9 is false.'], review: teacher('4 = −4 + k gives k = 8; only (2, 6) satisfies both 6 > 3 and 6 ≤ 6.') },
    check: () => {
      const k = 4 + 4; const ok = (x: number, y: number) => y > 2 * x - 1 && y <= -x + k;
      return k === 8 && ok(2, 6) && !ok(3, 5) && near(5, 2 * 3 - 1) && !ok(4, 3) && 3 <= -4 + k && !ok(-1, 10) && 10 > 2 * -1 - 1;
    },
  },
  {
    id: 'm-ineq-05',
    stem: r`Maya earns \$12 per hour tutoring and $k$ dollars per hour working at a bookstore. Last week she tutored for 5 hours, worked 10 hours at the bookstore, and earned \$210. This week she wants to earn at least \$270 and can work no more than 22 hours in total. If Maya tutors for 8 hours this week, what is the minimum number of whole hours she must work at the bookstore?`,
    answer: ['12'],
    steps: [
      r`**Find $k$ from last week.** $12(5) + 10k = 210$, so $10k = 150$ and $k = 15$ dollars per hour.`,
      r`**Earnings needed from the bookstore.** Tutoring this week pays $12 \times 8 = 96$ dollars, so she needs at least $270 - 96 = 174$ dollars more: $15b \ge 174$, so $b \ge 11.6$.`,
      r`**Round up, then check the time limit.** A whole number of hours that reaches the goal must be at least 12. Time: $8 + 12 = 20 \le 22$. ✓`,
      r`**Answer.** The minimum is $12$ hours (earning $96 + 180 = 276$ dollars).`,
    ],
    why: [
      r`11: rounding $11.6$ down gives only 165 dollars from the bookstore, and $96 + 165 = 261$ dollars is less than 270.`,
      r`14: this is the maximum number of bookstore hours allowed by the 22-hour limit ($22 - 8$), not the minimum needed to reach 270 dollars.`,
      r`18: this divides 270 by $k = 15$ and ignores the 96 dollars Maya earns tutoring this week.`,
    ],
    strategy: 'Find the bookstore rate from last week first. Then the earnings goal gives the floor (round up), and the hour limit must not rule it out.',
    meta: { concepts: ['finding a rate from a linear equation', 'modeling with an inequality', 'rounding up for a minimum', 'checking a second constraint'], twist: 'After finding the rate k = 15, the student must round 11.6 up and confirm the 22-hour limit allows it.', review: teacher('60 + 10k = 210 gives k = 15; 96 + 15(12) = 276 ≥ 270, 96 + 15(11) = 261 < 270, and 8 + 12 ≤ 22.') },
    check: () => {
      const k = (210 - 12 * 5) / 10;
      const b = Math.min(...ints(0, 40).filter((h) => 12 * 8 + k * h >= 270 && 8 + h <= 22));
      return k === 15 && b === 12 && 12 * 8 + k * 11 < 270 && 22 - 8 === 14 && 270 / k === 18;
    },
  },
  {
    id: 'm-ineq-06',
    stem: r`In the inequality $|2x - 5| < k$, $k$ is a constant. The value $x = 0$ satisfies the inequality, and the value $x = -1$ does not. How many integers $x$ satisfy the inequality?`,
    choices: [r`$4$`, r`$5$`, r`$6$`, r`$7$`], answer: 2,
    steps: [
      r`**Use the two values.** $x = 0$ gives $|-5| = 5 < k$, so $k > 5$. $x = -1$ gives $|-7| = 7$, which must not be less than $k$, so $k \le 7$. Together, $5 < k \le 7$.`,
      r`**Use symmetry.** $|2x - 5| = 2\left|x - \frac{5}{2}\right|$ is symmetric about $x = \frac{5}{2}$. The integer $5$ mirrors $0$ (both give 5), and $6$ mirrors $-1$ (both give 7).`,
      r`**List the integers.** For any $k$ with $5 < k \le 7$, the integers that work are exactly those giving $|2x - 5| \le 5$: $0, 1, 2, 3, 4, 5$. The integers $-1$ and $6$ give 7, which fails.`,
      r`**Count.** That is $6$ integers, whatever the exact value of $k$. Choice C.`,
    ],
    why: [
      r`4 treats $5 < k$ as $k = 5$ and solves $|2x - 5| < 5$, which keeps only 1, 2, 3 and 4; but $x = 0$ must be a solution.`,
      r`5 forgets to count 0, which is an integer and is given as a solution: $|0 - 5| = 5 < k$.`,
      r`Correct. For every allowed $k$, the integers 0 through 5 satisfy the inequality, and no others do.`,
      r`7 counts 6 as a solution, but $6$ mirrors $-1$: $|12 - 5| = 7$, and $7 < k$ fails because $k \le 7$.`,
    ],
    concept: '|2x − 5| < k describes the numbers within k/2 of 5/2, a set symmetric about 5/2. Each point condition gives a bound on k.',
    strategy: 'Turn the two given values into bounds on k, then use the symmetry about 5/2 to see which integers always work.',
    trap: 'Treating k > 5 as k = 5, or counting 6 without noticing it mirrors −1.',
    remember: 'Integers that mirror each other about the center give the same absolute value, so they are in or out together.',
    meta: { concepts: ['absolute value inequalities', 'bounds on a constant from point conditions', 'symmetry about the center', 'counting integers'], twist: 'k is not fixed, only bounded (5 < k ≤ 7); the student must see that every allowed k gives the same six integers.', mistakes: ['Treats 5 < k as k = 5, so the strict inequality keeps only 1 through 4.', 'Forgets to count 0, which is given as a solution.', null, 'Counts 6 as a solution, missing that 6 mirrors −1 and gives 7.'], review: teacher('for every k in (5, 7] the integer solutions are 0 through 5; with k = 5 they are 1 through 4.') },
    check: () => {
      const counts = new Set<number>();
      for (let k = 5.001; k <= 7; k += 0.001) {
        const s = solutions((x) => Math.abs(2 * x - 5) < k);
        if (!(Math.abs(0 - 5) < k) || Math.abs(-2 - 5) < k) return false;
        counts.add(s.length);
      }
      return counts.size === 1 && counts.has(6) && sameList(solutions((x) => Math.abs(2 * x - 5) < 7), [0, 1, 2, 3, 4, 5]) && solutions((x) => Math.abs(2 * x - 5) < 5).length === 4;
    },
  },
  {
    id: 'm-ineq-07',
    stem: r`$$y \le -2x + 12$$ $$y \ge \tfrac{1}{2}x + k$$ $$x \ge 0$$ In the given system of inequalities, $k$ is a constant. In the $xy$-plane, the greatest possible $x$-coordinate of a point in the solution set is 4. What is the greatest possible $y$-coordinate of a point in the solution set?`,
    answer: ['12'],
    steps: [
      r`**The rightmost point is where the slanted boundaries meet.** A point needs $\frac{1}{2}x + k \le y \le -2x + 12$, which is possible only while $\frac{1}{2}x + k \le -2x + 12$. The greatest $x$ is where the two lines cross, so they cross at $x = 4$.`,
      r`**Find $k$.** At $x = 4$: $-2(4) + 12 = 4$, so $\frac{1}{2}(4) + k = 4$, and $k = 2$.`,
      r`**Find the highest point.** The upper boundary $y = -2x + 12$ falls as $x$ grows, so $y$ is greatest at the smallest allowed $x$, which is $x = 0$. There $2 \le y \le 12$.`,
      r`**Answer.** The greatest possible $y$-coordinate is $12$, at the corner $(0, 12)$.`,
    ],
    why: [
      r`4: this is the $y$-coordinate of the corner where the slanted lines meet, $(4, 4)$; that corner is the rightmost point of the region, not the highest.`,
      r`2: this is the value of $k$, the $y$-intercept of the lower boundary, which is the lowest point on the $y$-axis, not the highest.`,
      r`6: this is the $x$-intercept of $y = -2x + 12$, which is outside the region because the lower boundary is above the upper one there.`,
    ],
    concept: 'The solution set of a system of inequalities is a region. Its extreme coordinates occur at corners, where boundary lines meet.',
    strategy: 'Use the given greatest x to locate the corner where the slanted lines cross, find k there, then check the corners for the greatest y.',
    trap: 'Answering with the corner used to find k instead of the corner the question asks about.',
    remember: 'For "greatest/least possible coordinate in a region," check the vertices.',
    desmos: r`Graph the three inequalities with $k = 2$. The region is a triangle with vertices $(0, 2)$, $(0, 12)$ and $(4, 4)$; the highest is $(0, 12)$.`,
    meta: { concepts: ['systems of inequalities as regions', 'the intersection of two lines', 'finding a constant from a vertex', 'extreme values at vertices'], twist: 'After using the rightmost corner to find k = 2, the student must find a different corner, the highest one.', review: teacher('with k = 2 the lines meet at (4, 4); the region is the triangle (0, 2), (0, 12), (4, 4), whose greatest y is 12.') },
    check: () => {
      const k = -2 * 4 + 12 - 4 / 2;
      let bx = -Infinity, by = -Infinity;
      for (let x = 0; x <= 20; x += 0.01) for (let y = -5; y <= 20; y += 0.05) if (y <= -2 * x + 12 + 1e-9 && y >= x / 2 + k - 1e-9) { bx = Math.max(bx, x); by = Math.max(by, y); }
      return k === 2 && near(bx, 4, 0.011) && near(by, 12, 1e-6) && near(-2 * 6 + 12, 0);
    },
  },
  {
    id: 'm-ineq-09',
    stem: r`$$y < -\tfrac{3}{4}x + k$$ $$x > 0$$ $$y > 0$$ In the given system of inequalities, $k$ is a constant, and the point $(4, 3)$ lies on the boundary line of the first inequality. How many points $(x, y)$ with integer coordinates are in the solution set of the system?`,
    answer: ['17'],
    steps: [
      r`**Find $k$.** $(4, 3)$ is on $y = -\frac{3}{4}x + k$: $3 = -3 + k$, so $k = 6$.`,
      r`**Count column by column.** For each positive integer $x$, count the positive integers $y$ with $y < -\frac{3}{4}x + 6$. $x = 1$: $y < 5.25$, 5 values. $x = 2$: $y < 4.5$, 4 values. $x = 3$: $y < 3.75$, 3 values.`,
      r`$x = 4$: $y < 3$, 2 values ($(4, 3)$ is on the line and is excluded). $x = 5$: $y < 2.25$, 2 values. $x = 6$: $y < 1.5$, 1 value. $x = 7$: $y < 0.75$, none.`,
      r`**Total.** $5 + 4 + 3 + 2 + 2 + 1 = 17$.`,
    ],
    why: [
      r`18: this counts the point $(4, 3)$, which lies exactly on the boundary line. The inequality is strict, so boundary points are excluded.`,
      r`24: this is the area of the triangle formed by the line and the axes ($\frac{1}{2} \cdot 8 \cdot 6$), which is not the number of lattice points inside it.`,
    ],
    strategy: 'Find k from the point on the line, then work column by column. Watch for the column where the boundary value is a whole number: that point is on the line.',
    meta: { concepts: ['finding a constant from a point on a line', 'systems of inequalities', 'counting lattice points'], twist: 'After finding k = 6, the student must count lattice points column by column and leave out the given boundary point.', review: teacher('k = 6; a brute-force count of integer points with y < −0.75x + 6, x > 0, y > 0 gives 17.') },
    check: () => {
      const k = 3 + 0.75 * 4; let n = 0, onLine = 0;
      for (const x of ints(-20, 20)) for (const y of ints(-20, 20)) { if (y < -0.75 * x + k && x > 0 && y > 0) n++; if (y === -0.75 * x + k && x > 0 && y > 0) onLine++; }
      return k === 6 && n === 17 && onLine === 1 && near(0.5 * 8 * 6, 24);
    },
  },
  {
    id: 'm-x-ineq-01',
    stem: r`In the $xy$-plane, the solution set of the inequality $|x| + |y| \le k$, where $k$ is a positive constant, is a region with area 18. How many ordered pairs of integers $(x, y)$ satisfy the inequality?`,
    answer: ['25'],
    steps: [
      r`**Find $k$ from the area.** $|x| + |y| \le k$ is a square turned on its corner (a diamond) with vertices $(\pm k, 0)$ and $(0, \pm k)$. Its diagonals are both $2k$, so its area is $\frac{1}{2}(2k)(2k) = 2k^2$. Then $2k^2 = 18$ and $k = 3$.`,
      r`**Count by columns.** If $x = 0$, then $|y| \le 3$: 7 values of $y$. If $x = \pm 1$, then $|y| \le 2$: 5 values each, so 10 pairs.`,
      r`If $x = \pm 2$, then $|y| \le 1$: 3 values each, so 6 pairs. If $x = \pm 3$, then $y = 0$: 2 pairs.`,
      r`**Total.** $7 + 10 + 6 + 2 = 25$.`,
    ],
    why: [
      r`18: this is the area of the diamond-shaped region, not the number of lattice points in it.`,
      r`12: this counts only the points on the boundary $|x| + |y| = 3$ and leaves out the 13 points inside.`,
      r`49: this counts the whole $7 \times 7$ square of points with $|x| \le 3$ and $|y| \le 3$, including corners such as $(3, 3)$ that are outside the diamond.`,
    ],
    concept: '|x| + |y| ≤ k is a diamond centered at the origin with area 2k². Counting integer solutions means listing systematically.',
    strategy: 'Find k from the area first. Then fix x and count y; the counts follow a pattern (7, 5, 3, 1), with each nonzero x-value occurring twice.',
    meta: { concepts: ['absolute value inequalities in two variables', 'the area of a rhombus', 'counting lattice points'], twist: 'After finding k = 3 from the area, the student must count lattice points column by column.', review: teacher('2k² = 18 gives k = 3; a brute-force count of |x| + |y| ≤ 3 gives 25, and 2(9) + 2(3) + 1 = 25.') },
    check: () => {
      const k = Math.sqrt(18 / 2); let n = 0, edge = 0, square = 0;
      for (const x of ints(-5, 5)) for (const y of ints(-5, 5)) { const s = Math.abs(x) + Math.abs(y); if (s <= k) n++; if (s === k) edge++; if (Math.abs(x) <= k && Math.abs(y) <= k) square++; }
      return k === 3 && n === 25 && edge === 12 && square === 49;
    },
  },
  {
    id: 'm-c-ineq-02',
    stem: r`A student needs at least 30 credits to graduate and has already earned $c$ credits. She plans to take $x$ courses worth 3 credits each and $y$ courses worth 4 credits each. Taking exactly 7 three-credit courses and no four-credit courses would bring her total to exactly 30 credits. Which inequality represents the possible values of $x$ and $y$ that will let her graduate?`,
    choices: [r`$3x + 4y \ge 21$`, r`$3x + 4y \ge 30$`, r`$3x + 4y \le 21$`, r`$3x + 4y \ge 9$`], answer: 0,
    steps: [
      r`**Find $c$.** Seven three-credit courses give $3(7) = 21$ credits, and $c + 21 = 30$, so $c = 9$.`,
      r`**Write the total.** New credits: $3x + 4y$. Total: $9 + 3x + 4y$, and "at least 30" means $9 + 3x + 4y \ge 30$.`,
      r`**Simplify.** Subtract 9: $3x + 4y \ge 21$. Choice A.`,
    ],
    why: [
      r`Correct. She has $c = 9$ credits, so she needs at least 21 more from the new courses.`,
      r`This forgets the $c = 9$ credits she has already earned; it would require 30 new credits.`,
      r`"At least" means $\ge$, not $\le$; this inequality would cap her new credits at 21.`,
      r`This uses 9, the credits she has already earned, as the number of credits she still needs.`,
    ],
    strategy: 'Use the 7-course fact to find c. Then write total = existing + new, compare with the requirement, and simplify.',
    meta: { concepts: ['finding a constant from a linear equation', 'modeling with an inequality in two variables'], twist: 'After finding c = 9, the student must move it to the other side to get the credits still needed.', mistakes: [null, 'Forgets the c = 9 credits already earned, requiring 30 new credits.', 'Reverses the inequality, reading "at least" as ≤.', 'Uses c = 9, the credits already earned, as the credits still needed.'], review: teacher('c + 21 = 30 gives c = 9; 9 + 3x + 4y ≥ 30 is 3x + 4y ≥ 21, and (7, 0) gives exactly 30.') },
    check: () => {
      const c = 30 - 3 * 7; const grad = (x: number, y: number) => c + 3 * x + 4 * y >= 30;
      return c === 9 && ints(0, 12).every((x) => ints(0, 12).every((y) => grad(x, y) === (3 * x + 4 * y >= 21))) && grad(7, 0) && !grad(6, 0) && !(3 * 7 + 4 * 0 >= 30);
    },
  },
  {
    id: 'm-c-ineq-03',
    stem: r`A field trip costs \$450 for the bus plus $p$ dollars per student. A trip for 40 students would cost \$1,030. The school's budget for the trip is \$2,000, and the bus holds at most 110 students. What is the maximum number of students who can go on the trip?`,
    answer: ['106'],
    steps: [
      r`**Find $p$.** $450 + 40p = 1030$, so $40p = 580$ and $p = 14.5$ dollars per student.`,
      r`**Budget.** $450 + 14.5s \le 2000$, so $14.5s \le 1550$ and $s \le 106.9$. A whole number of students that stays within budget is at most 106.`,
      r`**Bus.** The bus allows up to 110 students, so it does not rule out 106. Both limits hold at 106.`,
      r`**Answer.** 106 students, costing $450 + 14.5(106) = 1987$ dollars.`,
    ],
    why: [
      r`107: this rounds 106.9 up; 107 students would cost $450 + 14.5(107) = 2001.50$ dollars, over budget.`,
      r`110: this is the bus capacity; the budget is the tighter limit here.`,
      r`137: this divides 2,000 by 14.5 and ignores the 450 dollars for the bus.`,
    ],
    concept: 'When several constraints apply, the answer must satisfy all of them; the tightest one wins.',
    strategy: 'Find the price per student first. Then solve each constraint separately and take the smaller maximum.',
    meta: { concepts: ['finding a rate from a linear equation', 'modeling with an inequality', 'rounding down for a maximum', 'comparing two constraints'], twist: 'After finding p = 14.5, the student must round 106.9 down and compare with the bus limit of 110.', review: teacher('450 + 40p = 1,030 gives p = 14.5; 450 + 14.5(106) = 1,987 ≤ 2,000 and 450 + 14.5(107) = 2,001.5 > 2,000.') },
    check: () => {
      const p = (1030 - 450) / 40;
      const s = Math.max(...ints(0, 300).filter((n) => 450 + p * n <= 2000 && n <= 110));
      return p === 14.5 && s === 106 && 450 + p * 107 > 2000 && Math.floor(2000 / p) === 137;
    },
  },
  {
    id: 'm-c-ineq-04',
    stem: r`In the inequality $-4 \le k - 3x < 11$, $k$ is a constant. The greatest value of $x$ that satisfies the inequality is 3. How many integers $x$ satisfy the inequality?`,
    answer: ['5'],
    steps: [
      r`**Find $k$.** $-4 \le k - 3x$ gives $3x \le k + 4$, so $x \le \dfrac{k + 4}{3}$. The greatest solution is 3, so $\dfrac{k + 4}{3} = 3$ and $k = 5$.`,
      r`**Solve the other half.** $5 - 3x < 11$ gives $-3x < 6$; dividing by $-3$ reverses the symbol: $x > -2$.`,
      r`**Combine.** $-2 < x \le 3$: $-2$ is excluded and 3 is included.`,
      r`**List and count.** $-1, 0, 1, 2, 3$: five integers. Check $x = 3$: $5 - 9 = -4$, allowed by $\le$. ✓`,
    ],
    why: [
      r`4: this leaves out 3, which IS included because the left inequality is $\le$ (and the problem says 3 is a solution).`,
      r`6: this includes $-2$, but $x > -2$ is strict, so $-2$ is excluded: $5 + 6 = 11$, and $11 < 11$ is false.`,
    ],
    strategy: 'Find k from the given greatest solution, then solve the other half, flipping the symbol when you divide by −3, and list the integers.',
    meta: { concepts: ['compound inequalities', 'finding a constant from an endpoint', 'dividing by a negative number', 'counting integers'], twist: 'After finding k = 5, the student must solve the other half and count integers with one strict and one inclusive end.', review: teacher('(k + 4)/3 = 3 gives k = 5; −4 ≤ 5 − 3x < 11 has integer solutions −1 through 3.') },
    check: () => {
      const k = 3 * 3 - 4; const s = solutions((x) => -4 <= k - 3 * x && k - 3 * x < 11);
      return k === 5 && sameList(s, [-1, 0, 1, 2, 3]) && Math.max(...s) === 3;
    },
  },
  {
    id: 'm-ineq-n2',
    stem: r`A van can carry at most $L$ pounds. The driver weighs 180 pounds, and each box weighs 45 pounds. With the driver and 20 boxes on board, the van is exactly 120 pounds under its limit. Which inequality represents the possible numbers of boxes, $b$, the van can carry along with the driver?`,
    choices: [r`$45b \le 1{,}200$`, r`$180 + 45b \ge 1{,}200$`, r`$180 + 45b \le 1{,}080$`, r`$180 + 45b \le 1{,}200$`], answer: 3,
    steps: [
      r`**Find $L$.** The driver and 20 boxes weigh $180 + 45(20) = 1{,}080$ pounds, which is 120 pounds under the limit: $L = 1{,}080 + 120 = 1{,}200$.`,
      r`**Total weight.** The driver contributes 180 pounds no matter what, and each box adds 45: $180 + 45b$.`,
      r`**Translate "at most."** The total can be at most $L$: $180 + 45b \le 1{,}200$. Choice D.`,
    ],
    why: [
      r`This leaves out the driver's 180 pounds, which also count toward the van's limit of 1,200 pounds.`,
      r`"At most" means $\le$; this inequality says the load must be at least 1,200 pounds.`,
      r`1,080 pounds is the load with the driver and 20 boxes; the limit is 120 pounds more than that.`,
      r`Correct. $L = 1{,}080 + 120 = 1{,}200$, and the driver plus the boxes can be at most 1,200 pounds.`,
    ],
    strategy: 'Find the limit L from the 20-box load first. Then write the total weight and translate "at most" to ≤.',
    meta: { concepts: ['finding a constant from a described quantity', 'modeling with an inequality'], twist: 'After writing the total weight, the student must first find the limit L from the 20-box load and the 120 pounds of room left.', mistakes: ["Forgets the driver's 180 pounds, which also count toward the limit.", 'Reverses the inequality, reading the limit as a minimum load.', 'Uses 1,080 pounds, the load with 20 boxes, as the limit and forgets the 120 pounds of room left.', null], review: teacher('L = 180 + 900 + 120 = 1,200; 180 + 45b ≤ 1,200 allows b ≤ 22.') },
    check: () => {
      const L = 180 + 45 * 20 + 120;
      return L === 1200 && 180 + 45 * 20 === 1080 && Math.max(...ints(0, 60).filter((b) => 180 + 45 * b <= L)) === 22 && Math.max(...ints(0, 60).filter((b) => 45 * b <= L)) === 26;
    },
  },
  {
    id: 'm-ineq-n3',
    stem: r`In the inequality $|x - a| < 6$, $a$ is a constant. The solution set of the inequality is an interval whose right endpoint is 10. How many integers $x$ satisfy the inequality?`,
    answer: ['11'],
    steps: [
      r`**Read the absolute value as distance.** $|x - a| < 6$ means $x$ is less than 6 units from $a$: $a - 6 < x < a + 6$.`,
      r`**Find $a$.** The right endpoint is $a + 6 = 10$, so $a = 4$, and the solution set is $-2 < x < 10$.`,
      r`**List the integers.** Strictly between $-2$ and 10: $-1, 0, 1, \dots, 9$.`,
      r`**Count.** $9 - (-1) + 1 = 11$ integers. (Including $-2$ and 10 would give 13; the strict $<$ excludes them.)`,
    ],
    why: [
      r`13: this includes both endpoints, $-2$ and 10. The inequality is strict, so they do not count.`,
      r`12: this includes one endpoint, or computes $10 - (-2) = 12$, which overcounts by one.`,
      r`6: this counts only the integers from 4 to 9, the right half of the interval, forgetting the left half below $a = 4$.`,
    ],
    strategy: 'Write the interval as a − 6 < x < a + 6, use the given endpoint to find a, then count integers, excluding strict endpoints.',
    meta: { concepts: ['absolute value as distance', 'finding a constant from an endpoint', 'counting integers'], twist: 'After finding a = 4, the student must find the other endpoint and count integers strictly inside.', review: teacher('a + 6 = 10 gives a = 4; |x − 4| < 6 holds for the integers −1 through 9.') },
    check: () => {
      const a = 10 - 6; const s = solutions((x) => Math.abs(x - a) < 6);
      return a === 4 && s.length === 11 && s[0] === -1 && s[10] === 9 && solutions((x) => Math.abs(x - a) <= 6).length === 13;
    },
  },
  {
    id: 'm-ineq-n5',
    stem: r`A club sells pizza slices for \$2.50 each and drinks for $k$ dollars each. Selling 40 slices and 80 drinks would raise \$200. The club needs to raise at least \$400 and can sell at most 220 items in total. What is the least number of pizza slices the club must sell to meet both conditions?`,
    answer: ['100'],
    steps: [
      r`**Find $k$.** $2.50(40) + 80k = 200$, so $80k = 100$ and $k = 1.25$ dollars per drink.`,
      r`**Use every item allowed.** To need as few slices as possible, sell as many drinks as allowed: $d = 220 - p$.`,
      r`**Money.** $2.50p + 1.25(220 - p) \ge 400$, so $1.25p + 275 \ge 400$, $1.25p \ge 125$, and $p \ge 100$.`,
      r`**Check.** 100 slices and 120 drinks raise $250 + 150 = 400$ dollars with exactly 220 items. ✓`,
    ],
    why: [
      r`160: this is $400 \div 2.50$, the number of slices needed if no drinks were sold at all.`,
      r`120: this is the number of drinks in the best combination, not the number of pizza slices.`,
      r`125: this stops at $1.25p \ge 125$ and answers 125 without dividing by 1.25.`,
    ],
    strategy: 'Find the drink price from the 40-and-80 sale. Then, to minimize slices, push drinks to their maximum, 220 − p.',
    meta: { concepts: ['finding a price from a linear equation', 'systems of inequalities', 'optimizing with a tight constraint'], twist: 'After finding k = 1.25, the student must see that the item limit is tight and substitute d = 220 − p.', review: teacher('100 + 80k = 200 gives k = 1.25; 2.5(100) + 1.25(120) = 400 and 2.5(99) + 1.25(121) = 398.75.') },
    check: () => {
      const k = (200 - 2.5 * 40) / 80;
      const best = Math.min(...ints(0, 220).filter((p) => ints(0, 220 - p).some((d) => 2.5 * p + k * d >= 400)));
      return k === 1.25 && best === 100 && 2.5 * 99 + k * 121 < 400 && 400 / 2.5 === 160 && 125 / k === 100;
    },
  },
  {
    id: 'm-ineq-n6',
    stem: r`A phone plan costs \$40 per month, plus \$0.10 for each text message sent after the first $n$ texts. In a month in which Ana sent 260 texts, her bill was \$46. This month Ana expects to send $t$ texts, more than the number of free texts, and wants her bill to be at most \$55. Which inequality represents this situation?`,
    choices: [r`$40 + 0.10(t - 200) \le 55$`, r`$40 + 0.10t \le 55$`, r`$40 + 0.10(t - 200) \ge 55$`, r`$0.10(t - 200) \le 40 + 55$`], answer: 0,
    steps: [
      r`**Find $n$.** The bill for 260 texts was $40 + 0.10(260 - n) = 46$, so $0.10(260 - n) = 6$, $260 - n = 60$, and $n = 200$ free texts.`,
      r`**Count the charged texts.** Only texts after the first 200 cost extra: $t - 200$ of them. The bill is $40 + 0.10(t - 200)$.`,
      r`**Translate "at most 55 dollars."** $40 + 0.10(t - 200) \le 55$. Choice A.`,
    ],
    why: [
      r`Correct. With $n = 200$, it charges only the texts after the first 200 and caps the bill at 55 dollars.`,
      r`This charges for every text, including the first $n = 200$, which are free under the plan.`,
      r`"At most" means less than or equal to; this inequality says the bill must be at least 55 dollars.`,
      r`This adds the 40-dollar monthly fee to the limit instead of to the bill; the fee is part of what she pays.`,
    ],
    strategy: 'Find the number of free texts from the 260-text month first. Then build the bill and attach the inequality sign from the words.',
    meta: { concepts: ['finding a constant from a linear equation', 'modeling a charge above a threshold', 'translating words into an inequality'], twist: 'After finding n = 200 from last month, the student must build the bill with t − 200 and attach "at most."', mistakes: [null, 'Charges every text, forgetting the n = 200 free texts.', 'Reverses the inequality, reading "at most" as ≥.', 'Adds the 40-dollar fee to the limit instead of to the bill.'], review: teacher('40 + 0.10(260 − n) = 46 gives n = 200; 40 + 0.10(t − 200) ≤ 55 allows up to 350 texts.') },
    check: () => {
      const n = 260 - (46 - 40) / 0.1;
      const bill = (t: number) => 40 + 0.1 * Math.max(0, t - n);
      return near(n, 200) && ints(201, 500).every((t) => (bill(t) <= 55 + 1e-9) === (40 + 0.1 * (t - 200) <= 55 + 1e-9)) && Math.max(...ints(201, 500).filter((t) => bill(t) <= 55 + 1e-9)) === 350;
    },
  },
  {
    id: 'm-ineq-n7',
    stem: r`In the inequality $3 - \dfrac{2x - 1}{5} > x - k$, $k$ is a constant. When $x = 6$, the right side of the inequality equals 2. What is the greatest integer value of $x$ that satisfies the inequality?`,
    answer: ['5'],
    steps: [
      r`**Find $k$.** $6 - k = 2$, so $k = 4$, and the inequality is $3 - \dfrac{2x - 1}{5} > x - 4$.`,
      r`**Clear the fraction.** Multiply every term on both sides by 5 (positive, so the symbol stays): $15 - (2x - 1) > 5x - 20$. Distribute the minus sign: $16 - 2x > 5x - 20$.`,
      r`**Isolate $x$.** Add $2x$ and 20 to both sides: $36 > 7x$, so $x < \dfrac{36}{7} \approx 5.14$.`,
      r`**Pick the greatest integer.** 5. Check $x = 5$: $3 - \dfrac{9}{5} = 1.2 > 1$. ✓ And $x = 6$: $3 - \dfrac{11}{5} = 0.8 > 2$ is false.`,
    ],
    why: [
      r`6: this rounds $\frac{36}{7} \approx 5.14$ up, but $x$ must be less than $\frac{36}{7}$; $x = 6$ gives $0.8 > 2$, which is false.`,
      r`4: this writes $15 - 2x - 1$ without distributing the minus sign, which gives $34 > 7x$ and $x < 4.86$.`,
    ],
    strategy: 'Find k from the given value first. Then put the numerator in parentheses before multiplying by 5 and distributing the negative.',
    meta: { concepts: ['finding a constant by substitution', 'clearing fractions in an inequality', 'distributing a negative sign', 'the greatest integer below a boundary'], twist: 'After finding k = 4 and solving to x < 36/7, the student must step down to the greatest integer, 5.', review: teacher('6 − k = 2 gives k = 4; x = 5 gives 1.2 > 1 and x = 6 gives 0.8 > 2, which is false.') },
    check: () => {
      const k = 6 - 2; const ok = (x: number) => 3 - (2 * x - 1) / 5 > x - k;
      const slip = (x: number) => 15 - 2 * x - 1 > 5 * x - 20;
      return k === 4 && Math.max(...solutions(ok)) === 5 && Math.max(...solutions(slip)) === 4;
    },
  },
  {
    id: 'm-ineq-n9',
    stem: r`A school club can spend at most \$500 on a trip. Renting the bus costs \$180, and admission costs $a$ dollars per student. A trip for 10 students would cost \$340. What is the greatest number of students who can go on the trip?`,
    answer: ['20'],
    steps: [
      r`**Find $a$.** $180 + 10a = 340$, so $10a = 160$ and $a = 16$ dollars per student.`,
      r`**Write the limit.** The bus is a one-time 180 dollars, plus 16 dollars for each of $n$ students: $180 + 16n \le 500$.`,
      r`**Solve.** $16n \le 320$, so $n \le 20$.`,
      r`**Answer.** 20 students, which costs exactly $180 + 320 = 500$ dollars, allowed by "at most."`,
    ],
    why: [
      r`31: this divides 500 by 16 and ignores the 180-dollar cost of the bus.`,
      r`19: this treats "at most 500 dollars" as "less than 500 dollars"; spending exactly 500 dollars is allowed.`,
      r`34: this divides 340 by 10, the cost of the 10-student trip, and stops before using the 500-dollar limit.`,
    ],
    strategy: 'Find the admission price from the 10-student trip. Then subtract the fixed bus cost from the limit and divide by the per-student cost.',
    meta: { concepts: ['finding a rate from a linear equation', 'modeling with an inequality', 'including the boundary for "at most"'], twist: 'After finding a = 16, the student must solve the budget inequality and keep the boundary value 20.', review: teacher('180 + 10a = 340 gives a = 16; 180 + 16(20) = 500 and 180 + 16(21) = 516.') },
    check: () => {
      const a = (340 - 180) / 10;
      return a === 16 && Math.max(...ints(0, 100).filter((n) => 180 + a * n <= 500)) === 20 && Math.floor(500 / a) === 31;
    },
  },
  {
    id: 'm-ineq-n11',
    stem: r`In the inequality $3 < \dfrac{2n + 1}{3} < k$, $k$ is a constant. When $n = 13$, the expression $\dfrac{2n + 1}{3}$ equals $k$. How many positive integers $n$ satisfy the inequality?`,
    answer: ['8'],
    steps: [
      r`**Find $k$.** $\dfrac{2(13) + 1}{3} = \dfrac{27}{3} = 9$, so $k = 9$.`,
      r`**Clear the fraction in all three parts.** Multiply by 3: $9 < 2n + 1 < 27$. Subtract 1: $8 < 2n < 26$. Divide by 2: $4 < n < 13$.`,
      r`**List the integers.** The strict inequalities exclude 4 and 13, leaving $5, 6, 7, 8, 9, 10, 11, 12$.`,
      r`**Count.** $12 - 5 + 1 = 8$ integers.`,
    ],
    why: [
      r`10: this counts from 4 through 13, but both ends are excluded by the strict inequalities.`,
      r`9: this includes one endpoint, 4 or 13, which the strict inequalities exclude; 13 gives $9 < 9$, which is false.`,
    ],
    strategy: 'Find k by substituting n = 13. Then apply each step to all three parts and count integers strictly between the bounds.',
    meta: { concepts: ['finding a constant by substitution', 'compound inequalities with a fraction', 'counting integers'], twist: 'After finding k = 9, the student must solve the compound inequality and leave out both strict endpoints.', review: teacher('k = 27/3 = 9; 3 < (2n + 1)/3 < 9 holds for n = 5 through 12.') },
    check: () => {
      const k = (2 * 13 + 1) / 3; const s = solutions((n) => n > 0 && 3 < (2 * n + 1) / 3 && (2 * n + 1) / 3 < k);
      return k === 9 && sameList(s, [5, 6, 7, 8, 9, 10, 11, 12]);
    },
  },
  {
    id: 'm-ineq-n13',
    stem: r`A rideshare company charges a \$3 booking fee plus $r$ dollars per mile. A 4-mile ride costs \$10. Ana has \$25 to spend on a ride. What is the greatest whole number of miles she can travel?`,
    answer: ['12'],
    steps: [
      r`**Find $r$.** $3 + 4r = 10$, so $4r = 7$ and $r = 1.75$ dollars per mile.`,
      r`**Apply the budget.** $3 + 1.75m \le 25$, so $1.75m \le 22$ and $m \le 12.57$.`,
      r`**Round down.** The greatest whole number not above 12.57 is 12. (13 miles would cost $3 + 1.75(13) = 25.75$ dollars.)`,
      r`**Answer.** 12 miles, costing $3 + 21 = 24$ dollars.`,
    ],
    why: [
      r`13: this rounds 12.57 up; 13 miles would cost 25.75 dollars, more than Ana has.`,
      r`14: this ignores the 3-dollar booking fee, since $25 \div 1.75 \approx 14.3$.`,
      r`10: this divides 25 by 2.5, using $10 \div 4$ as the rate without subtracting the 3-dollar fee from the 4-mile ride.`,
    ],
    strategy: 'Find the rate per mile from the 4-mile ride, remembering the fee. Then subtract the fee from the budget, divide, and round down.',
    meta: { concepts: ['finding a rate from a linear equation', 'modeling with an inequality', 'rounding down for a maximum'], twist: 'After finding r = 1.75, the student must round 12.57 down to stay within budget.', review: teacher('3 + 4r = 10 gives r = 1.75; 3 + 1.75(12) = 24 ≤ 25 and 3 + 1.75(13) = 25.75 > 25.') },
    check: () => {
      const r1 = (10 - 3) / 4;
      return r1 === 1.75 && Math.max(...ints(0, 50).filter((m) => 3 + r1 * m <= 25)) === 12 && Math.floor(25 / r1) === 14 && Math.floor(25 / (10 / 4)) === 10;
    },
  },
  {
    id: 'm-ineq-n14',
    stem: r`In the inequality $-3 < 2 - \dfrac{x}{2} \le k$, $k$ is a constant. The least value of $x$ that satisfies the inequality is $-4$. Which of the following is a possible value of $2x + 1$?`,
    choices: [r`$-9$`, r`$-8$`, r`$-7$`, r`$21$`], answer: 2,
    steps: [
      r`**Find $k$.** $2 - \dfrac{x}{2} \le k$ gives $-\dfrac{x}{2} \le k - 2$; multiplying by $-2$ reverses the symbol: $x \ge 4 - 2k$. The least solution is $-4$, so $4 - 2k = -4$ and $k = 4$.`,
      r`**Solve the other half.** $-3 < 2 - \dfrac{x}{2}$ gives $-5 < -\dfrac{x}{2}$; multiplying by $-2$ reverses the symbol: $x < 10$. So $-4 \le x < 10$.`,
      r`**Turn it into a statement about $2x + 1$.** Multiply by 2: $-8 \le 2x < 20$. Add 1: $-7 \le 2x + 1 < 21$.`,
      r`**Test the choices.** $-7$ is allowed (the left end is included, at $x = -4$). $-9$ and $-8$ are too small, and 21 is excluded. Choice C.`,
    ],
    why: [
      r`$-9$ doubles $x = -4$ and subtracts 1 instead of adding 1; $2x + 1 = -9$ would need $x = -5$, which is too small.`,
      r`$-8$ doubles $x = -4$ but forgets to add 1; $2x + 1 = -8$ would need $x = -4.5$, below the least solution.`,
      r`Correct. With $k = 4$, $x = -4$ is the least solution, and it gives $2(-4) + 1 = -7$.`,
      r`21 would need $x = 10$, but the inequality excludes 10 because $-3 < 2 - 5$ is false.`,
    ],
    strategy: 'Find k from the least solution, solve the other half for x, then transform the interval into one for 2x + 1.',
    meta: { concepts: ['compound inequalities', 'finding a constant from an endpoint', 'multiplying by a negative number', 'transforming an interval'], twist: 'After solving for x, the student must turn −4 ≤ x < 10 into an interval for 2x + 1.', mistakes: ['Doubles x = −4 and subtracts 1 instead of adding 1.', 'Doubles x = −4 but forgets to add 1.', null, 'Treats the excluded endpoint x = 10 as included, giving 2(10) + 1 = 21.'], review: teacher('4 − 2k = −4 gives k = 4; −3 < 2 − x/2 ≤ 4 is −4 ≤ x < 10, so −7 ≤ 2x + 1 < 21.') },
    check: () => {
      const k = (4 + 4) / 2; const ok = (x: number) => -3 < 2 - x / 2 && 2 - x / 2 <= k;
      const possible = (v: number) => ok((v - 1) / 2);
      return k === 4 && sameSet(ok, (x) => -4 <= x && x < 10) && possible(-7) && !possible(-9) && !possible(-8) && !possible(21);
    },
  },
  {
    id: 'm-ineq-n16',
    stem: r`In the inequality $5n - 3 < 2n + k$, $k$ is a constant. When $n = 7$, the two sides of the inequality are equal. What is the greatest integer $n$ that satisfies the inequality?`,
    answer: ['6'],
    steps: [
      r`**Find $k$.** At $n = 7$: $5(7) - 3 = 32$ and $2(7) + k = 14 + k$, so $14 + k = 32$ and $k = 18$.`,
      r`**Solve.** $5n - 3 < 2n + 18$. Subtract $2n$ and add 3: $3n < 21$, so $n < 7$.`,
      r`**Apply the strict inequality.** $n = 7$ makes the sides equal ($32 < 32$ is false), so 7 is excluded.`,
      r`**Answer.** The greatest integer is 6. Check: $5(6) - 3 = 27 < 2(6) + 18 = 30$. ✓`,
    ],
    why: [
      r`7: this makes both sides equal ($32 = 32$), but the inequality is strict, so 7 is excluded.`,
      r`18: this is the value of $k$, found in the first step, not the greatest integer value of $n$.`,
      r`21: this is the value of $3n$ at the boundary, not the value of $n$.`,
    ],
    strategy: 'Use the equal-sides fact to find k, then solve. The value that makes the sides equal is the boundary, and a strict < excludes it.',
    meta: { concepts: ['finding a constant by substitution', 'solving a linear inequality', 'strict boundaries'], twist: 'After finding k = 18, the student must notice that n = 7 is the boundary and step down to 6.', review: teacher('32 = 14 + k gives k = 18; 5n − 3 < 2n + 18 is n < 7, and n = 6 gives 27 < 30.') },
    check: () => {
      const k = 5 * 7 - 3 - 2 * 7; const s = solutions((n) => 5 * n - 3 < 2 * n + k);
      return k === 18 && Math.max(...s) === 6 && !s.includes(7);
    },
  },
  {
    id: 'm-ineq-n18',
    stem: r`In the inequality $3 < k - 5x \le 17$, $k$ is a constant. When $x = -1$, the expression $k - 5x$ equals 7. What is the least integer value of $x$ that satisfies the inequality?`,
    answer: ['-3'],
    steps: [
      r`**Find $k$.** $k - 5(-1) = 7$, so $k + 5 = 7$ and $k = 2$. The inequality is $3 < 2 - 5x \le 17$.`,
      r`**Subtract 2 from all three parts.** $1 < -5x \le 15$.`,
      r`**Divide all parts by $-5$ and reverse both symbols.** $-\dfrac{1}{5} > x \ge -3$, that is, $-3 \le x < -\dfrac{1}{5}$.`,
      r`**Pick the least integer.** $-3$ is included. Check: $2 - 5(-3) = 17$, and $3 < 17 \le 17$. ✓ The answer is $-3$.`,
    ],
    why: [
      r`$-1$: this is the greatest integer that works, not the least; the interval runs from $-3$ up to $-\frac{1}{5}$.`,
      r`3: this forgets to reverse the symbols when dividing by $-5$, getting $-\frac{1}{5} < x \le 3$.`,
      r`$-4$: this goes one step past the included end $-3$; $2 - 5(-4) = 22$, which is greater than 17.`,
    ],
    strategy: 'Find k by substituting x = −1. Then apply each step to all three parts, flip both symbols when dividing by −5, and rewrite smallest to largest.',
    meta: { concepts: ['finding a constant by substitution', 'compound inequalities', 'dividing by a negative number'], twist: 'After finding k = 2 and flipping the symbols, the student must report the least integer, the included end −3.', review: teacher('k + 5 = 7 gives k = 2; 3 < 2 − 5x ≤ 17 is −3 ≤ x < −0.2, with integer solutions −3, −2, −1.') },
    check: () => {
      const k = 7 + 5 * -1; const s = solutions((x) => 3 < k - 5 * x && k - 5 * x <= 17);
      return k === 2 && sameList(s, [-3, -2, -1]);
    },
  },
  {
    id: 'm-ineq-n19',
    stem: r`A caterer charges a \$250 setup fee plus \$18 per guest for the first $n$ guests and \$15 per guest for each guest beyond the first $n$. Catering for 60 guests costs \$1,300. A family wants to spend at most \$1,500 on catering for $g$ guests, where $g$ is greater than $n$. Which inequality represents this situation?`,
    choices: [r`$250 + 18g \le 1{,}500$`, r`$250 + 15g \le 1{,}500$`, r`$250 + 18(50) + 15g \le 1{,}500$`, r`$1{,}150 + 15(g - 50) \le 1{,}500$`], answer: 3,
    steps: [
      r`**Find $n$.** For 60 guests: $250 + 18n + 15(60 - n) = 1300$, so $250 + 900 + 3n = 1300$, $3n = 150$, and $n = 50$.`,
      r`**Cost of the fee and the first 50 guests.** $250 + 18(50) = 1150$ dollars.`,
      r`**Cost of the extra guests.** There are $g - 50$ guests beyond the first 50, at 15 dollars each: $15(g - 50)$.`,
      r`**Total and limit.** $1150 + 15(g - 50) \le 1500$. Choice D.`,
    ],
    why: [
      r`This charges 18 dollars for every guest, ignoring the lower 15-dollar rate for guests beyond the first 50.`,
      r`This charges 15 dollars for every guest, ignoring the higher 18-dollar rate for the first 50 guests.`,
      r`This counts the first 50 guests twice: $15g$ includes them again at 15 dollars each.`,
      r`Correct. With $n = 50$, the fee and first 50 guests cost 1,150 dollars, and the other $g - 50$ guests cost 15 dollars each.`,
    ],
    strategy: 'Find where the price changes from the 60-guest total. Then cost the full first tier, and add only the guests beyond it at the lower rate.',
    meta: { concepts: ['finding a constant from a linear equation', 'tiered pricing', 'modeling with an inequality'], twist: 'After finding n = 50 from the 60-guest total, the student must split the guests into the two tiers.', mistakes: ['Charges 18 dollars for every guest, ignoring the lower rate beyond the first 50.', 'Charges 15 dollars for every guest, ignoring the higher rate for the first 50.', 'Counts the first 50 guests twice, since 15g includes them again.', null], review: teacher('250 + 18n + 15(60 − n) = 1,300 gives n = 50; 1,150 + 15(g − 50) ≤ 1,500 allows up to 73 guests.') },
    check: () => {
      const n = (1300 - 250 - 15 * 60) / 3;
      const cost = (g: number) => 250 + 18 * Math.min(g, n) + 15 * Math.max(0, g - n);
      return n === 50 && cost(60) === 1300 && ints(51, 200).every((g) => (cost(g) <= 1500) === (1150 + 15 * (g - 50) <= 1500)) && Math.max(...ints(51, 200).filter((g) => cost(g) <= 1500)) === 73;
    },
  },
  {
    id: 'm-ineq-n21',
    stem: r`The sum of three consecutive integers is at least $k$ and less than 160, where $k$ is a constant. There are exactly four possible sets of three such integers. What is the least possible value of the greatest of the three integers?`,
    answer: ['51'],
    steps: [
      r`**Name the integers.** Call them $m$, $m + 1$, $m + 2$; their sum is $3m + 3$.`,
      r`**Use the upper limit.** $3m + 3 < 160$ gives $m < 52.\overline{3}$, so the largest allowed $m$ is 52.`,
      r`**Use "exactly four sets."** The four sets must be $m = 52, 51, 50, 49$. So $m = 49$ (sum 150) is allowed and $m = 48$ (sum 147) is not: $147 < k \le 150$. The value of $k$ is not fixed, but the smallest set is.`,
      r`**Answer the question asked.** The smallest set is 49, 50, 51, so the least possible value of the greatest integer is 51.`,
    ],
    why: [
      r`49: this is the least of the three integers in the smallest set, not the greatest of the three.`,
      r`52: this is the greatest integer in the set 50, 51, 52, which leaves out the fourth set, 49, 50, 51.`,
      r`54: this is the greatest integer in the largest set, 52, 53, 54, not in the smallest set.`,
    ],
    concept: 'Translate the conditions into a compound inequality. A count of solutions can pin down the extreme case even when a constant is not fixed.',
    strategy: 'Use the upper limit to find the largest set, count down four sets, then report the greatest integer of the smallest set.',
    trap: 'Reporting the smallest integer, or counting only three sets.',
    remember: 'Least m → least largest value, m + 2.',
    meta: { concepts: ['consecutive integers', 'compound inequalities', 'counting solutions to bound a constant'], twist: 'k is only bounded (147 < k ≤ 150), so the student must use the count of four sets, then answer with m + 2.', review: teacher('for every k in (147, 150] the allowed m are 49 to 52, and the least greatest integer is 51.') },
    check: () => {
      for (let k = 147.01; k <= 150; k += 0.01) {
        const ms = solutions((m) => 3 * m + 3 >= k && 3 * m + 3 < 160);
        if (ms.length !== 4 || Math.min(...ms) + 2 !== 51) return false;
      }
      return solutions((m) => 3 * m + 3 >= 147 && 3 * m + 3 < 160).length === 5 && solutions((m) => 3 * m + 3 >= 150.01 && 3 * m + 3 < 160).length === 3;
    },
  },
  {
    id: 'm-ineq-n22',
    stem: r`The solution set of an inequality is all real numbers $x$ whose distance from $c$ on the number line is less than 5, where $c$ is a constant. The number 8 is an endpoint of the solution set, and 0 is in the solution set. Which inequality has this solution set?`,
    choices: [r`$|x - 3| < 5$`, r`$|x + 3| < 5$`, r`$|x - 13| < 5$`, r`$|x - 3| > 5$`], answer: 0,
    steps: [
      r`**Distance on a number line.** The distance between $x$ and $c$ is $|x - c|$, so the set is $|x - c| < 5$, the interval $c - 5 < x < c + 5$.`,
      r`**Use the endpoint.** 8 is an endpoint, so $c + 5 = 8$ (then $c = 3$) or $c - 5 = 8$ (then $c = 13$).`,
      r`**Use the point 0.** With $c = 3$ the set is $-2 < x < 8$, which contains 0. With $c = 13$ the set is $8 < x < 18$, which does not. So $c = 3$.`,
      r`**Answer.** $|x - 3| < 5$. Choice A.`,
    ],
    why: [
      r`Correct. With $c = 3$, the set is $-2 < x < 8$: it has 8 as an endpoint and contains 0.`,
      r`$|x + 3|$ is the distance from $-3$, not from 3; its solution set, $-8 < x < 2$, does not have 8 as an endpoint.`,
      r`$|x - 13| < 5$ is the interval $8 < x < 18$; it has 8 as an endpoint but does not contain 0.`,
      r`This describes the points more than 5 away from 3, the outside of the interval, not the inside.`,
    ],
    concept: '|x − c| is the distance between x and c, so |x − c| < r is the interval from c − r to c + r.',
    strategy: 'An endpoint gives two possible centers. Use the point that must be in the set to choose between them.',
    trap: 'Writing |x + c| for the distance from c, or stopping at the first center that fits the endpoint.',
    meta: { concepts: ['absolute value as distance', 'finding a constant from an endpoint', 'testing a point to choose a case'], twist: 'The endpoint gives two possible centers, 3 and 13, and the student must use the point 0 to rule one out.', mistakes: [null, 'Flips the sign inside, writing x + 3, which measures distance from −3.', 'Treats 8 as the left endpoint, so c = 13, and skips the check that 0 is in the set.', 'Reverses the inequality, describing numbers more than 5 away from 3.'], review: teacher('c = 3 gives −2 < x < 8, which contains 0; c = 13 gives 8 < x < 18, which does not.') },
    check: () => {
      const cs = [8 - 5, 8 + 5].filter((c) => Math.abs(0 - c) < 5);
      return cs.length === 1 && cs[0] === 3 && sameSet((x) => Math.abs(x - 3) < 5, (x) => -2 < x && x < 8) && !(Math.abs(0 - 13) < 5) && !(Math.abs(8 + 3) < 5 || Math.abs(7.9 + 3) < 5);
    },
  },
  {
    id: 'm-ineq-n23',
    stem: r`A shipping container can hold a maximum load of 12,000 kilograms and already holds 3,400 kilograms of cargo. A company will add 50 boxes that weigh $b$ kilograms each, along with some number of crates that weigh 70 kilograms each. Adding the 50 boxes and 100 crates would exceed the maximum load by 650 kilograms. What is the maximum number of crates that can be added along with the 50 boxes without exceeding the maximum load?`,
    answer: ['90'],
    steps: [
      r`**Find $b$.** $3400 + 50b + 70(100) = 12000 + 650$, so $50b = 12650 - 10400 = 2250$ and $b = 45$.`,
      r`**Room left after the cargo and boxes.** $12000 - 3400 - 50(45) = 12000 - 3400 - 2250 = 6350$ kilograms.`,
      r`**Fit the crates.** $70c \le 6350$, so $c \le 90.7$.`,
      r`**Round down.** 90 crates (6,300 kg) fit; 91 crates would add 6,370 kg, over the limit.`,
    ],
    why: [
      r`91: this rounds 90.7 up, which would exceed the maximum load by 20 kilograms.`,
      r`122: this ignores the weight of the 50 boxes: $8600 \div 70 \approx 122.9$.`,
    ],
    strategy: 'Find the box weight from the overload fact. Then subtract every known load before dividing by the crate weight, and round down.',
    meta: { concepts: ['finding a constant from a linear equation', 'modeling a capacity with an inequality', 'rounding down for a maximum'], twist: 'After finding b = 45, the student must subtract every known load and round 90.7 down.', review: teacher('3,400 + 50b + 7,000 = 12,650 gives b = 45; 3,400 + 2,250 + 70(90) = 11,950 ≤ 12,000 and 70(91) brings it to 12,020.') },
    check: () => {
      const b = (12000 + 650 - 3400 - 70 * 100) / 50;
      return b === 45 && Math.max(...ints(0, 300).filter((c) => 3400 + 50 * b + 70 * c <= 12000)) === 90 && Math.floor((12000 - 3400) / 70) === 122;
    },
  },
  {
    id: 'm-ineq-n24',
    stem: r`$$y \le -x + k$$ $$y \ge 2x - 3$$ In the given system of inequalities, $k$ is a constant, and the point $(1, 5)$ lies on the boundary line of the first inequality. What is the greatest possible $x$-coordinate of a point in the solution set of the system?`,
    answer: ['3'],
    steps: [
      r`**Find $k$.** $(1, 5)$ is on $y = -x + k$: $5 = -1 + k$, so $k = 6$.`,
      r`**Picture the region.** Points must lie on or below $y = -x + 6$ and on or above $y = 2x - 3$.`,
      r`**Find where the lines cross.** $-x + 6 = 2x - 3$ gives $x = 3$ (and $y = 3$). For $x > 3$, the lower boundary $2x - 3$ is above the upper boundary $-x + 6$, so no $y$ fits between them.`,
      r`**Answer.** The greatest possible $x$-coordinate is 3, at the point $(3, 3)$.`,
    ],
    why: [
      r`6: this is the $x$-intercept of $y = -x + 6$; at $x = 6$ the system needs $y \le 0$ and $y \ge 9$ at once.`,
      r`1.5: this is the $x$-intercept of $y = 2x - 3$, not the vertex of the region.`,
      r`1: this is the $x$-coordinate of the given point $(1, 5)$, which is in the region but is not its rightmost point.`,
    ],
    strategy: 'Find k from the point on the line. Then find where the boundary lines meet and test a point beyond it.',
    meta: { concepts: ['finding a constant from a point on a line', 'systems of inequalities as regions', 'the intersection of two lines'], twist: 'After finding k = 6, the student must find the vertex where the boundaries cross, not an intercept.', review: teacher('5 = −1 + k gives k = 6; −x + 6 = 2x − 3 at x = 3, and a grid search finds no solution with x > 3.') },
    check: () => {
      const k = 5 + 1; let bx = -Infinity;
      for (let x = -10; x <= 10; x += 0.01) if (2 * x - 3 <= -x + k + 1e-9) bx = Math.max(bx, x);
      return k === 6 && near(bx, 3, 0.011) && 2 * 6 - 3 > -6 + k && near(2 * 1.5 - 3, 0);
    },
  },
  {
    id: 'm-ineq-n25',
    stem: r`In the inequality $|k - 2x| > 7$, $k$ is a constant. When $x = 5$, the two sides of the inequality are equal, and $x = 0$ is not a solution. Which of the following describes all values of $x$ that satisfy the inequality?`,
    choices: [r`$-2 < x < 5$`, r`$x < -5$ or $x > 2$`, r`$x < 5$ or $x > 12$`, r`$x < -2$ or $x > 5$`], answer: 3,
    steps: [
      r`**Find $k$.** At $x = 5$: $|k - 10| = 7$, so $k = 17$ or $k = 3$. With $k = 17$, $x = 0$ gives $17 > 7$, a solution, which is not allowed. So $k = 3$.`,
      r`**Split into two cases.** $|3 - 2x| > 7$ means $3 - 2x > 7$ or $3 - 2x < -7$.`,
      r`**Solve each, flipping when dividing by $-2$.** $-2x > 4$ gives $x < -2$. $-2x < -10$ gives $x > 5$.`,
      r`**Combine with "or."** $x < -2$ or $x > 5$: choice D. Check: $x = 6$ gives $|-9| = 9 > 7$ ✓; $x = 0$ gives $3$, not greater than 7 ✓.`,
    ],
    why: [
      r`This is the solution of $|3 - 2x| < 7$, the values close to $\tfrac{3}{2}$; "greater than" gives the values far from it.`,
      r`This solves $|2x + 3| > 7$, changing the sign of the 3, which moves the center from $\tfrac{3}{2}$ to $-\tfrac{3}{2}$.`,
      r`This uses $k = 17$, the other value that makes the sides equal at $x = 5$; but then $x = 0$ would be a solution.`,
      r`Correct. With $k = 3$: $3 - 2x > 7$ gives $x < -2$, and $3 - 2x < -7$ gives $x > 5$.`,
    ],
    strategy: 'The equal-sides fact gives two possible values of k; use the non-solution x = 0 to choose. Then split into two cases, flipping when you divide by −2.',
    meta: { concepts: ['absolute value equations with two cases', 'finding a constant and testing a point', 'absolute value inequalities'], twist: 'The boundary gives two values of k, and the student must use x = 0 to rule out k = 17 before solving.', mistakes: ['Writes the "between" interval, the solution of the less-than inequality, instead of the "or" set.', 'Changes the sign of the 3, solving |2x + 3| > 7 instead.', 'Uses k = 17, the other value that puts 5 on the boundary, and skips the check at x = 0.', null], review: teacher('|k − 10| = 7 gives k = 3 or 17; only k = 3 makes x = 0 a non-solution, and |3 − 2x| > 7 is x < −2 or x > 5.') },
    check: () => {
      const ks = [10 + 7, 10 - 7].filter((k) => !(Math.abs(k - 0) > 7));
      const ok = (k: number) => (x: number) => Math.abs(k - 2 * x) > 7;
      return ks.length === 1 && ks[0] === 3 && sameSet(ok(3), (x) => x < -2 || x > 5) && sameSet(ok(17), (x) => x < 5 || x > 12) && sameSet((x) => Math.abs(2 * x + 3) > 7, (x) => x < -5 || x > 2);
    },
  },
  {
    id: 'm-ineq-n26',
    stem: r`A store sells notebooks for \$3 each and pens for $p$ dollars each. Four notebooks and 6 pens cost \$21. Maria wants to spend at most \$30 and buy at least 12 items in total. What is the maximum number of notebooks Maria can buy?`,
    answer: ['8'],
    steps: [
      r`**Find $p$.** $3(4) + 6p = 21$, so $6p = 9$ and $p = 1.5$ dollars per pen.`,
      r`**Translate.** $n$ notebooks and $q$ pens: items $n + q \ge 12$, money $3n + 1.5q \le 30$. To maximize notebooks, buy the fewest pens the item rule allows: $q = 12 - n$.`,
      r`**Substitute into the budget.** $3n + 1.5(12 - n) \le 30$, so $1.5n + 18 \le 30$, $1.5n \le 12$, and $n \le 8$.`,
      r`**Check.** 8 notebooks and 4 pens: 12 items and $24 + 6 = 30$ dollars. ✓ With 9 notebooks she needs 3 pens: $27 + 4.5 = 31.5$ dollars, over budget.`,
    ],
    why: [
      r`10: this ignores the 12-item requirement, spending all 30 dollars on notebooks.`,
      r`12: this ignores the budget, buying 12 notebooks for 36 dollars.`,
      r`4: this is the number of pens in the best combination, not the number of notebooks.`,
    ],
    concept: 'When maximizing one variable under two constraints, push the other variable to its smallest allowed value.',
    strategy: 'Find the pen price first. Then write both inequalities and substitute the minimum number of pens, 12 − n.',
    meta: { concepts: ['finding a price from a linear equation', 'systems of inequalities', 'optimizing with a tight constraint'], twist: 'After finding p = 1.5, the student must see that the item rule is tight and substitute q = 12 − n.', review: teacher('12 + 6p = 21 gives p = 1.5; 8 notebooks and 4 pens cost 30, and 9 notebooks need 3 pens, costing 31.5.') },
    check: () => {
      const p = (21 - 12) / 6;
      const best = Math.max(...ints(0, 20).filter((n) => ints(0, 40).some((q) => n + q >= 12 && 3 * n + p * q <= 30)));
      return p === 1.5 && best === 8 && Math.floor(30 / 3) === 10;
    },
  },
];
