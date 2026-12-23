# Phase 2 interview questions

Answer aloud in under two minutes. Use your own lab results as examples.

## Application and design

1. Describe the application you worked on. How does a request travel through it?
2. When are microservices a bad idea?
3. Why does each service have its own database? What does that make harder?
4. What makes an application easy to run in containers? Name five properties.
5. How does the same build run in development and production with different settings?

## Reliability

6. Explain liveness and readiness. Give an example of a harmful health check.
7. Service A calls B, and B becomes slow. What happens to A, and how do you limit the damage?
8. When is it dangerous to repeat a failed request automatically?
9. What does idempotent mean for an API that takes orders?
10. How do you keep two customers from buying the last item?

## Operations

11. How do you follow one customer's request through several services?
12. What do you log, and what must never appear in a log?
13. Which four numbers would you watch for any web service?
14. What is high cardinality, and why does it hurt monitoring?
15. A service starts but answers 503. Walk me through your investigation.

## Scenario

16. Customers report "order failed", but some of them receive a parcel anyway. What could have happened, and how would you prove it?
