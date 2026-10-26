BEGIN;
--
-- Create model CIConnection
--
CREATE TABLE "ci_integration_ciconnection" ("id" char(32) NOT NULL PRIMARY KEY, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "remote_name" varchar(180) NOT NULL, "remote_repository_id" bigint unsigned NOT NULL CHECK ("remote_repository_id" >= 0), "repository_id" char(32) NOT NULL UNIQUE REFERENCES "workflow_repository" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model CIImport
--
CREATE TABLE "ci_integration_ciimport" ("id" char(32) NOT NULL PRIMARY KEY, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "remote_run_id" bigint unsigned NOT NULL CHECK ("remote_run_id" >= 0), "remote_attempt" integer unsigned NOT NULL CHECK ("remote_attempt" >= 0), "receipt" text NOT NULL CHECK ((JSON_VALID("receipt") OR "receipt" IS NULL)), "sha256" varchar(64) NOT NULL, "connection_id" char(32) NOT NULL REFERENCES "ci_integration_ciconnection" ("id") DEFERRABLE INITIALLY DEFERRED, "pipeline_id" char(32) NOT NULL UNIQUE REFERENCES "workflow_pipelinerun" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "ci_attempt_once" UNIQUE ("connection_id", "remote_run_id", "remote_attempt"));
CREATE INDEX "ci_integration_ciimport_connection_id_ebd4fd98" ON "ci_integration_ciimport" ("connection_id");
COMMIT;
