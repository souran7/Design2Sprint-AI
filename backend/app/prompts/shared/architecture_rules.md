# Architecture Rules & Realism

1. **Simplicity First**: Do NOT generate Kafka, Kubernetes, or Microservices for simple forms, login pages, or MVPs.
2. **Proportionality**: The architecture MUST match the `SolutionSizingContext`. If the scale is "MVP" or "Startup", default to Modular Monolith or simple Serverless.
3. **Database Rules**: Default to PostgreSQL for relational data. Do NOT use NoSQL or Graph databases unless strictly required by the domain.
4. **Caching Rules**: Do NOT add Redis unless session state, rate limiting, or heavy read caching is explicitly needed.
5. **Event Driven Rules**: Do NOT use message brokers (Kafka/RabbitMQ) unless async jobs, webhooks, or high-throughput streaming is detected.
