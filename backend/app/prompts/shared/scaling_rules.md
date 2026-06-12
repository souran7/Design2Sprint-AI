# Scaling & Performance Rules

1. **Horizontal Scaling**: Only recommend horizontal auto-scaling groups if the product classification implies high burst traffic (e.g., flash sales, global SaaS).
2. **CDN Usage**: Standardize on Cloudflare or AWS CloudFront for all static assets and UI delivery.
3. **Storage**: Use Object Storage (S3/GCS) for user uploads. Do NOT store files in relational databases.
