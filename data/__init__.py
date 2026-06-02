from .demo_saas import generate_saas_data, get_daily_metrics
from .demo_fintech import generate_fintech_data
from .demo_ecommerce import generate_ecommerce_data
from .demo_workforce import generate_workforce_data

DEMO_DATASETS = {
    "SaaS Product Analytics": generate_saas_data,
    "Fintech Transactions":   generate_fintech_data,
    "E-commerce Funnel":      generate_ecommerce_data,
    "Workforce Analytics":    generate_workforce_data,
}