# Phase 2 quiz

10 questions, 15 minutes, no notes. Pass: 8.

1. What is the difference between liveness and readiness?
2. The database is down. What happens if liveness checks the database, and why is that bad?
3. Why do we check and subtract the stock in one SQL statement?
4. Why is money stored in cents and not as 34.50?
5. `backend-api` answers 502 for one order and 504 for another. What is the difference?
6. Why does the metric use `/products/{product_id}` and not the real path?
7. What does `requirements.txt` contain that `requirements.in` does not? Why do we need both?
8. A colleague commits `.env` "only for testing". What do you do?
9. Why does the order service ignore a total sent by the caller?
10. Saving the order fails after the stock was reserved. What must happen next, and what if that fails too?
