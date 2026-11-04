# Phase 1D review migration; generated on a temporary copy, not applied.

import django.core.validators
import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("workflow", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="JobDependency",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.CreateModel(
            name="JobRun",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("job_key", models.CharField(max_length=48)),
                (
                    "stage",
                    models.CharField(
                        choices=[
                            ("CHECKS", "Checks"),
                            ("BUILD", "Build"),
                            ("TESTS", "Tests"),
                            ("PREPARE", "Prepare"),
                            ("DEMO_DELIVERY", "Demo Delivery"),
                            ("OBSERVE", "Observe"),
                        ],
                        max_length=16,
                    ),
                ),
                ("attempt", models.PositiveSmallIntegerField(default=1)),
                ("command_id", models.CharField(max_length=40)),
                ("timeout_s", models.PositiveSmallIntegerField(default=5)),
                ("max_attempts", models.PositiveSmallIntegerField(default=1)),
                ("execution_context", models.JSONField(blank=True, default=dict)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("QUEUED", "Queued"),
                            ("RUNNING", "Running"),
                            ("SUCCEEDED", "Succeeded"),
                            ("FAILED", "Failed"),
                            ("SKIPPED", "Skipped"),
                            ("TIMED_OUT", "Timed Out"),
                            ("CANCELLED", "Cancelled"),
                        ],
                        default="QUEUED",
                        max_length=12,
                    ),
                ),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("finished_at", models.DateTimeField(blank=True, null=True)),
                ("duration_ms", models.BigIntegerField(blank=True, null=True)),
                ("exit_code", models.BigIntegerField(blank=True, null=True)),
                ("skip_reason", models.CharField(blank=True, max_length=120)),
                ("error_summary", models.CharField(blank=True, max_length=240)),
                ("stdout", models.TextField(blank=True, max_length=65536)),
                ("stderr", models.TextField(blank=True, max_length=65536)),
                ("output_truncated", models.BooleanField(default=False)),
                (
                    "needs",
                    models.ManyToManyField(
                        related_name="dependents",
                        through="workflow.JobDependency",
                        through_fields=("job", "prerequisite"),
                        to="workflow.jobrun",
                    ),
                ),
            ],
        ),
        migrations.AddField(
            model_name="jobdependency",
            name="job",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="dependency_edges",
                to="workflow.jobrun",
            ),
        ),
        migrations.AddField(
            model_name="jobdependency",
            name="prerequisite",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="dependent_edges",
                to="workflow.jobrun",
            ),
        ),
        migrations.CreateModel(
            name="PipelineRun",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "manifest_artifact",
                    models.UUIDField(blank=True, editable=False, null=True),
                ),
                (
                    "trigger",
                    models.CharField(
                        choices=[
                            ("MANUAL", "Manual"),
                            ("COMMIT", "Commit"),
                            ("RERUN", "Rerun"),
                        ],
                        default="MANUAL",
                        max_length=8,
                    ),
                ),
                (
                    "mode",
                    models.CharField(
                        choices=[
                            ("LOCAL_DEMO", "Local Demo"),
                            ("OBSERVED_IMPORT", "Observed Import"),
                        ],
                        max_length=16,
                    ),
                ),
                (
                    "request_key",
                    models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
                ),
                (
                    "request_fingerprint",
                    models.CharField(
                        editable=False,
                        max_length=64,
                        validators=[
                            django.core.validators.RegexValidator(
                                "\\A[0-9a-f]{64}\\Z", "Expected a lowercase SHA256."
                            )
                        ],
                    ),
                ),
                ("manifest_snapshot", models.JSONField(blank=True, default=dict)),
                (
                    "manifest_sha256",
                    models.CharField(
                        blank=True,
                        max_length=64,
                        null=True,
                        validators=[
                            django.core.validators.RegexValidator(
                                "\\A[0-9a-f]{64}\\Z", "Expected a lowercase SHA256."
                            )
                        ],
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("QUEUED", "Queued"),
                            ("RUNNING", "Running"),
                            ("SUCCEEDED", "Succeeded"),
                            ("FAILED", "Failed"),
                            ("COMPLETED_WITH_ERRORS", "Completed With Errors"),
                            ("CANCELLED", "Cancelled"),
                            ("WAITING_ARTIFACT", "Waiting Artifact"),
                        ],
                        default="QUEUED",
                        max_length=24,
                    ),
                ),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("finished_at", models.DateTimeField(blank=True, null=True)),
                ("failure_summary", models.CharField(blank=True, max_length=240)),
                ("cancel_requested", models.BooleanField(default=False)),
                (
                    "commit",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="pipeline_runs",
                        to="workflow.commit",
                    ),
                ),
                (
                    "repository",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="pipeline_runs",
                        to="workflow.repository",
                    ),
                ),
                (
                    "rerun_of",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="reruns",
                        to="workflow.pipelinerun",
                    ),
                ),
            ],
        ),
        migrations.AddField(
            model_name="jobrun",
            name="pipeline_run",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="jobs",
                to="workflow.pipelinerun",
            ),
        ),
        migrations.AddConstraint(
            model_name="jobdependency",
            constraint=models.UniqueConstraint(
                fields=("job", "prerequisite"), name="wf_job_dependency_unique"
            ),
        ),
        migrations.AddConstraint(
            model_name="jobdependency",
            constraint=models.CheckConstraint(
                condition=models.Q(("job", models.F("prerequisite")), _negated=True),
                name="wf_job_dependency_not_self",
            ),
        ),
        migrations.AddConstraint(
            model_name="pipelinerun",
            constraint=models.CheckConstraint(
                condition=models.Q(("manifest_artifact__isnull", True)),
                name="wf_pipeline_artifact_reserved",
            ),
        ),
        migrations.AddConstraint(
            model_name="pipelinerun",
            constraint=models.CheckConstraint(
                condition=models.Q(("id", models.F("rerun_of_id")), _negated=True),
                name="wf_pipeline_not_self_rerun",
            ),
        ),
        migrations.AddConstraint(
            model_name="pipelinerun",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("finished_at__isnull", True),
                    ("started_at__isnull", True),
                    ("finished_at__gte", models.F("started_at")),
                    _connector="OR",
                ),
                name="wf_pipeline_dates",
            ),
        ),
        migrations.AddConstraint(
            model_name="jobrun",
            constraint=models.UniqueConstraint(
                fields=("pipeline_run", "job_key", "attempt"),
                name="wf_job_attempt_unique",
            ),
        ),
        migrations.AddConstraint(
            model_name="jobrun",
            constraint=models.CheckConstraint(
                condition=models.Q(("attempt__gte", 1), ("attempt__lte", 3)),
                name="wf_job_attempt_range",
            ),
        ),
        migrations.AddConstraint(
            model_name="jobrun",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("duration_ms__isnull", True),
                    ("duration_ms__gte", 0),
                    _connector="OR",
                ),
                name="wf_job_duration_nonnegative",
            ),
        ),
        migrations.AddConstraint(
            model_name="jobrun",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("finished_at__isnull", True),
                    ("started_at__isnull", True),
                    ("finished_at__gte", models.F("started_at")),
                    _connector="OR",
                ),
                name="wf_job_dates",
            ),
        ),
    ]
