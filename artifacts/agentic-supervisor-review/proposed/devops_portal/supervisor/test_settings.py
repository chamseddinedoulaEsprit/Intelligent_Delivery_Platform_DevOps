"""Isolated tests only: new schema via syncdb, proposed migration NEVER executed."""
from workflow.test_settings import *
MIGRATION_MODULES = {'supervisor':None}
