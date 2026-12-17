"""The metered AI check path.

Phase 3's structural guarantee lives here rather than in the autocheck framework: the framework
holds no provider credential and no model endpoint, so the only way it can reach a model is
:func:`hive_ai.checks.review.run_check`, and that function spends budget before it generates.
An unmetered AI check is therefore not something a course author can write by accident or on
purpose -- there is no code path to one.
"""
