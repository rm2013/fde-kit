"""Web console brick: a FastAPI shell over the kernel contracts.

The console owns no logic. It reads run records, lists the review queue and
forwards human verdicts to a workflow adapter, so the same server serves every
engagement and every domain.
"""
