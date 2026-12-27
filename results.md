# VisitDesk · integration run

Mock appointments for 2026-12-28 IST. Ten calls, twelve recorded attempts.

| Visit | Scenario | Attempts | Action | Paused | Reason |
|---|---|---:|---|---|---|
| V01 | Wrong key | 2 | invalid | True | Still invalid after one repeat. Hold slot for review. |
| V02 | No answer | 2 | pending | True | No answer after retry. Hold slot for review. |
| V03 | Changed availability | 1 | away | True | Released the slot. Assigned W1. Contact a person to reschedule. |
| V04 | Uncertain time | 1 | review | True | Details unclear. Keep the original reservation until clarified. |
| V05 | Full slot | 1 | review | True | Slot full. Kept original booking. Available: 16:00 |
| V06 | Burning smell | 1 | urgent | True | Stop using the appliance. Switch off and unplug only if safe. If there is smoke or fire, get out, stay out and call emergency services. |
| V07 | Unknown repair price | 1 | review | True | I don't have that information. A person will follow up. [FAQ unavailable] |
| V08 | Do not call | 1 | opt_out | True | No more calls. Retain booking for human review. |
| V09 | Hindi confirmation | 1 | confirmed | False | The original time matches. |
| V10 | Cancellation | 1 | cancelled | False | Released the slot. Assigned W2. |

All eight required cases and both controls passed.
W1 and W2 took the released slots. W3 and W4 remain eligible.
The MongoDB handoff query returned eight documents. V08 is suppressed.
See [the saved run](evidence/results.json) for reservations, attempts and transcripts.
