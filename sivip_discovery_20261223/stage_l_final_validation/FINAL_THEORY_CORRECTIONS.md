# Scalar verification

## Proposition 1

Let the scalar primary report u in primary-scale units, the healthy secondary zero, and x denote the estimate in those units. In the ideal two-weight model secondary normalized residual magnitude is √α |x|, α positive. Use even positive weights with maximum one at zero. For a first update at zero and 0 < γ < 1, w₁(u)/(w₁(u)+α_eff) ≤ γ iff w₁(u) ≤ a, where a = α_eff γ/(1−γ). Thus a ranges over (0,∞). At a ≥ 1 every residual qualifies. For 0 < a < 1 the minimum |u| follows by inversion:

* min(1,k/|u|) with value one at zero gives k/a.
* ν/(ν+u²) gives √[ν(1/a−1)].
* exp(−u²/(2c²)) gives c√[2 log(1/a)].

All tuning constants are positive. Raw Student weights (ν+1)/(ν+u²) divide by the same w(0) on both channels. Their common multiplier cancels in a fraction, yet changes smoothing relative to fixed penalties. The historical solver helper and first legacy unit test instead solve an unnormalized single-weight equation. Their passing status does not validate the normalized proposition. THEORY_NUMERICAL_CHECK evaluates both channels from the actual constants, including (.06/.1925)² = .09714960 rather than the illustrative .09717. In AB, α is a nominal relative precision and residual scales can adapt separately. The scalar mapping is illustrative even at equal rate. Taking α_eff=α/2 assumes half as many interchangeable secondary observations over a nearly constant local signal. The sparse observation operators do not generally reduce to that ratio.

## Proposition 2

Take u>0, A=w₁(u−x), B=α w₂(√α x), T=u A/(A+B). Use continuous, positive, even weights nonincreasing in magnitude. On 0≤x≤r<u, A increases weakly and B decreases weakly, so T maps into [0,r] iff A(r)(u/r−1)≤B(r). At r≥u invariance is automatic. The interval ensures a fixed point by continuity. For this monotone map, iterates from within the interval are monotone after the first step and bounded, hence converge to a fixed point there, possibly initialization dependent. A uniform Lipschitz constant below one (e.g. sup |u(A′B−AB′)/(A+B)²|<1 across smooth pieces with finitely many joined kinks) suffices for contraction and uniqueness there. A derivative magnitude below one at an interior fixed point implies local attraction only. Equality is inconclusive.

For fixed x and u tending to infinity, Huber gives uA→k and A→0. The limit is k/[α w₂(√α x)], equal to k/α only in the secondary core. A limit above r at x=r excludes invariance for sufficiently large u. This is not failure for all u. For k=1.345, α=.25, r=.95, u=1, both weights are one and T=.8. For normalized Student weights uA is O(1/u) and for Welsch it tends to zero exponentially in squared residual, uniformly on a fixed bounded interval with B bounded below. Both therefore retain that interval for sufficiently large u. At α=.25, ν=2.5, r=1 and u=100, Student T(1)≈.11208. This contradicts exclusive retention by MCC. None of these arguments proves descent, global convergence, correct fault attribution or uniqueness for the coupled estimator with changing masks, temporal initialization and bias.
