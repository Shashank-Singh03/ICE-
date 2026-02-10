"""Synthetic ticket data generator."""
import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models import Ticket
from database import engine, Base, SessionLocal

# Ticket templates by category
TICKET_TEMPLATES = {
    "authentication_failure": {
        "systems": ["SSO Gateway", "LDAP Server", "OAuth Provider", "Active Directory", "Auth Service"],
        "titles": [
            "Unable to login - invalid credentials error",
            "SSO token expired unexpectedly",
            "Multi-factor authentication failing",
            "Password reset link not working",
            "Session timeout occurring too frequently",
            "API key authentication rejected",
            "JWT token validation failing",
            "SAML assertion error during login",
            "Kerberos ticket renewal failed",
            "Certificate-based auth not working"
        ],
        "descriptions": [
            "Users report receiving 'Invalid credentials' error despite correct password. Issue started after recent deployment.",
            "SSO tokens are expiring after 5 minutes instead of configured 8 hours. Affecting multiple users.",
            "MFA codes from authenticator app being rejected. Time sync appears correct on user devices.",
            "Password reset emails contain expired tokens. Users unable to reset passwords.",
            "Users being logged out every 2-3 minutes. Session cookies appear to be cleared.",
            "API key returns 401 Unauthorized. Key was regenerated but issue persists.",
            "JWT validation fails with 'signature mismatch'. Keys were rotated yesterday.",
            "SAML response shows 'Assertion expired' error. IDP and SP clocks are synchronized.",
            "Kerberos tickets not being renewed automatically. Affects domain-joined workstations.",
            "Client certificate authentication failing with SSL handshake error."
        ]
    },
    "database_connection_error": {
        "systems": ["PostgreSQL Cluster", "MySQL Primary", "MongoDB Atlas", "Redis Cache", "Elasticsearch"],
        "titles": [
            "Database connection pool exhausted",
            "Query timeout on production database",
            "Replication lag causing stale reads",
            "Connection refused to database server",
            "Deadlock detected in transaction",
            "Max connections limit reached",
            "Database failover not completing",
            "Slow query affecting application",
            "Index corruption detected",
            "Connection string parsing error"
        ],
        "descriptions": [
            "Connection pool shows 0 available connections. Application throwing 'pool exhausted' errors.",
            "Complex report query timing out after 30 seconds. Query plan shows full table scan.",
            "Read replicas showing 5+ minute lag. Users seeing outdated data in reports.",
            "Database refusing new connections. Error: 'too many connections from this host'.",
            "Multiple transactions stuck in deadlock. Requires manual intervention to resolve.",
            "PostgreSQL reporting max_connections of 100 reached. Connection pooler not helping.",
            "Automatic failover triggered but standby not promoted. Manual failover required.",
            "Single query consuming 100% CPU on database. Query runs for 45+ minutes.",
            "btree index on orders table showing corruption. Queries returning incorrect results.",
            "Application unable to parse connection string with special characters in password."
        ]
    },
    "configuration_mismatch": {
        "systems": ["Config Server", "Kubernetes", "Consul", "Environment Manager", "Feature Flags"],
        "titles": [
            "Environment variable not loading",
            "Config file syntax error blocking startup",
            "Feature flag state inconsistent across pods",
            "Secret rotation broke application",
            "Configuration drift between environments",
            "YAML parsing failure in config",
            "Missing required configuration key",
            "Config version mismatch after deployment",
            "Environment-specific config in wrong env",
            "Configuration cache not invalidating"
        ],
        "descriptions": [
            "DATABASE_URL environment variable returning empty. ConfigMap appears correct.",
            "Application failing to start due to JSON syntax error in config.json line 47.",
            "Feature flag 'new_checkout_flow' enabled on 2 of 5 pods. Inconsistent user experience.",
            "Vault secret rotation updated password but application still using old value.",
            "Production config has debug logging enabled. Development has production database URL.",
            "YAML config rejected: 'could not find expected \":\"' on line 23. Indentation issue.",
            "Application requires 'SMTP_HOST' but key missing from configuration source.",
            "Deployed v2.3.1 but config server returning v2.2.9 configuration.",
            "Staging environment connecting to production Stripe API. Test charges hitting live.",
            "Configuration changes not reflecting for 15+ minutes. Manual restart required."
        ]
    },
    "permission_issue": {
        "systems": ["IAM Service", "RBAC Controller", "File System", "Cloud IAM", "Access Manager"],
        "titles": [
            "User role not granting expected access",
            "Service account missing permissions",
            "File permission denied on shared drive",
            "API endpoint returning 403 forbidden",
            "Cross-account access not working",
            "Permission inheritance broken",
            "Admin role unable to modify settings",
            "Group membership not syncing",
            "Temporary credentials expired early",
            "Resource policy blocking access"
        ],
        "descriptions": [
            "User with 'Editor' role cannot edit documents. Permission check shows 'Viewer' only.",
            "Lambda function unable to write to S3. IAM role appears to have s3:PutObject.",
            "Network share returning 'Access Denied'. User is member of correct AD group.",
            "REST API returning 403 for valid JWT. Token contains correct scopes.",
            "Cross-account role assumption failing. Trust policy seems correctly configured.",
            "Child folder not inheriting parent permissions. ACL shows explicit deny.",
            "Super admin role cannot access system settings page. Role has all permissions.",
            "Azure AD group membership changes not reflecting in application for 24+ hours.",
            "AWS STS credentials expiring after 15 minutes instead of 1 hour.",
            "S3 bucket policy blocking legitimate access. Principal ARN appears correct."
        ]
    },
    "service_timeout": {
        "systems": ["API Gateway", "Load Balancer", "Microservice Mesh", "CDN", "Message Queue"],
        "titles": [
            "API gateway timing out on requests",
            "Upstream service not responding",
            "Load balancer health checks failing",
            "Request queue backing up",
            "Circuit breaker tripping frequently",
            "DNS resolution taking too long",
            "TLS handshake timeout",
            "Keep-alive connections dropping",
            "Retry storm overwhelming service",
            "Cold start latency spike"
        ],
        "descriptions": [
            "API Gateway returning 504 after 29 seconds. Backend response takes 35 seconds.",
            "Payment service not responding to health probes. No errors in service logs.",
            "ALB marking 3 of 4 targets unhealthy. Targets appear to be running normally.",
            "RabbitMQ queue depth at 50000+ messages. Consumers processing slowly.",
            "Hystrix circuit breaker open. 50% of requests failing in last 10 seconds.",
            "DNS queries to service.internal taking 5+ seconds. Usually <10ms.",
            "TLS connections failing with 'connection reset'. Certificate appears valid.",
            "HTTP keep-alive connections closing after 30 seconds instead of 300.",
            "Failed request retries causing cascade failure. All replicas overwhelmed.",
            "Lambda cold starts taking 15+ seconds. Affecting user-facing API latency."
        ]
    },
    "integration_failure": {
        "systems": ["ETL Pipeline", "Webhook Handler", "Third-party API", "Message Broker", "Sync Service"],
        "titles": [
            "Webhook delivery failing",
            "Third-party API rate limited",
            "Data sync job stuck",
            "Message format incompatible",
            "OAuth callback not received",
            "API version deprecated",
            "Integration certificate expired",
            "Payload size exceeding limit",
            "Webhook signature validation failed",
            "Partner API returning errors"
        ],
        "descriptions": [
            "Stripe webhooks returning 500 error. Webhook secret appears correct.",
            "Salesforce API returning 429 Too Many Requests. Daily limit may be exceeded.",
            "Nightly data sync job running for 8+ hours. Usually completes in 30 minutes.",
            "Incoming JSON payload missing required 'customer_id' field. Schema changed.",
            "OAuth redirect not returning to application. Redirect URI appears whitelisted.",
            "Partner API v1 deprecated. Need to upgrade to v3 but breaking changes exist.",
            "Mutual TLS failing. Client certificate expired 2 days ago.",
            "Request body 15MB but API limit is 10MB. Need to implement chunking.",
            "GitHub webhook showing 'signature mismatch'. Secret was rotated recently.",
            "Twilio API returning 'Invalid Parameter' for previously working requests."
        ]
    }
}

SEVERITIES = ["critical", "high", "medium", "low"]
SEVERITY_WEIGHTS = [0.1, 0.25, 0.4, 0.25]


def generate_ticket(category: str, idx: int) -> dict:
    """Generate a single synthetic ticket."""
    template = TICKET_TEMPLATES[category]
    
    title_idx = idx % len(template["titles"])
    desc_idx = idx % len(template["descriptions"])
    system_idx = idx % len(template["systems"])
    
    # Add some variation to descriptions
    base_desc = template["descriptions"][desc_idx]
    variation = f" Ticket #{idx + 1000}. Reported by user_{random.randint(100, 999)}."
    
    # Random timestamp in last 30 days
    days_ago = random.randint(0, 30)
    hours_ago = random.randint(0, 23)
    timestamp = datetime.utcnow() - timedelta(days=days_ago, hours=hours_ago)
    
    return {
        "title": template["titles"][title_idx],
        "description": base_desc + variation,
        "timestamp": timestamp,
        "system_name": template["systems"][system_idx],
        "severity": random.choices(SEVERITIES, weights=SEVERITY_WEIGHTS)[0],
        "category": category
    }


def generate_all_tickets(count: int = 200) -> list[dict]:
    """Generate specified number of tickets across all categories."""
    tickets = []
    categories = list(TICKET_TEMPLATES.keys())
    tickets_per_category = count // len(categories)
    
    for category in categories:
        for i in range(tickets_per_category):
            tickets.append(generate_ticket(category, i))
    
    # Add remaining tickets to random categories
    remaining = count - len(tickets)
    for i in range(remaining):
        category = random.choice(categories)
        tickets.append(generate_ticket(category, tickets_per_category + i))
    
    random.shuffle(tickets)
    return tickets


def seed_database(session: Session, ticket_count: int = 200) -> int:
    """Seed database with synthetic tickets."""
    # Check if already seeded
    existing = session.query(Ticket).count()
    if existing >= ticket_count:
        return existing
    
    # Generate and insert tickets
    tickets_data = generate_all_tickets(ticket_count)
    
    for data in tickets_data:
        ticket = Ticket(**data)
        session.add(ticket)
    
    session.commit()
    return len(tickets_data)


def init_and_seed():
    """Initialize database and seed with tickets."""
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        count = seed_database(session, 200)
        print(f"Database seeded with {count} tickets")
    finally:
        session.close()


if __name__ == "__main__":
    init_and_seed()
