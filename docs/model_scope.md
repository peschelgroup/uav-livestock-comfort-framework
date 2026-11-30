# Model and task

The UAV approaches a stationary designated animal point at a fixed 0.25 m height difference. It stops within the arrival band at the 0.60 m endpoint and holds for two seconds. The arm remains folded. Deployment, contact, and treatment are subsequent tasks.

The arrival rule determines planned radial closing speed independently of the Comfort Score. Approach direction scales the maximum inward rate. Horizontal motion follows delayed requests with finite acceleration and braking. The motion calculation propagates queued commands and the subsequent stopping path before admitting a request.

The sound estimate uses a reference level and spherical spreading. There is no absolute sound-admission gate. Its scaled contribution and the context contribution enter a weighted internal index and logistic Comfort Score. A separate position check excludes the configured near-wake region.

For an initially grouped animal, companion separation is `G = max(0, min(1, (d_NN - d_NN_0) / ell_G))` while a neighbor remains present. Confirmed absence of all companions gives G=1. For an animal confirmed solitary at encounter start, G=0 without a neighbor distance. Unknown neighbor observations follow the input-validity rule. The initial social classification and initial neighbor-distance reference remain fixed through retreat and retry. Context is `B = beta_H H + beta_O O + beta_K K - beta_G G`. The baseline uses a five-meter separation scale and beta_G=0.25. Handling tolerance and enclosure have zero baseline coefficients. The Monte Carlo study samples all four coefficients, including beta_G over 0 to 1.

The controller compares live inputs with the fixed pre-approach reference. It sums adverse acoustic and context changes without allowing improvement in one channel to cancel deterioration in the other. Invalid observations command stopping. Loss of calmness or an adverse change reaching the threshold requests physical retreat. The UAV brakes, withdraws along the same corridor, stops at the observation destination, and reassesses. Its destination is the greater of the three-meter observation separation and separation when inward braking finishes.

A hazard, blocked retreat corridor, infeasible endpoint, exhausted retry allowance, or encounter deadline selects END. END does not reset when a hazard flag clears. At most two retries follow the initial attempt.

Animal observations and context disturbances are prescribed inputs. The evaluation does not predict animal movement or acceptance, classify imagery, or simulate arm operation, obstacle avoidance, flight attitude, or aerodynamic flight control. The geometric bounds use the stationary surface, aircraft envelope, and specified uncertainty allowances.
