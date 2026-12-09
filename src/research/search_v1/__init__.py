"""Search V001: a bounded campaign over predeclared investigations.

The controller runs Crucible, Whetstone and Temper in order for each declared
hypothesis, records every result hash and continues after a failed branch. It
does not generate hypotheses, call a model, acquire data or approve anything.
"""

VERSION = "SEARCH_CAMPAIGN_V001"
MANIFEST_SCHEMA = "SEARCH_CAMPAIGN_MANIFEST_V001"
SUMMARY_SCHEMA = "SEARCH_CAMPAIGN_SUMMARY_V001"
BANNER = "OFFLINE STAGE CONDUCTOR ONLY: NO HYPOTHESIS GENERATION OR AUTHORITY"
