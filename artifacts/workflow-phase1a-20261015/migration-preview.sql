BEGIN;
--
-- Create model Project
--
CREATE TABLE "workflow_project" ("id" char(32) NOT NULL PRIMARY KEY, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "name" varchar(160) NOT NULL, "slug" varchar(160) NOT NULL, "description" text NOT NULL, "owner_key" varchar(64) NULL, "archived" bool NOT NULL, "owner_user_id" integer NULL REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model Repository
--
CREATE TABLE "workflow_repository" ("id" char(32) NOT NULL PRIMARY KEY, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "name" varchar(160) NOT NULL, "kind" varchar(10) NOT NULL, "canonical_path" text NOT NULL, "path_key" varchar(64) NOT NULL UNIQUE, "default_branch" varchar(255) NOT NULL, "manifest_path" varchar(512) NULL, "manifest_sha256" varchar(64) NULL, "registration_status" varchar(10) NOT NULL, "validation_error" text NOT NULL, "last_scanned_at" datetime NULL, "project_id" char(32) NOT NULL REFERENCES "workflow_project" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model Commit
--
CREATE TABLE "workflow_commit" ("id" char(32) NOT NULL PRIMARY KEY, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "sha" varchar(64) NOT NULL, "parent_shas" text NOT NULL CHECK ((JSON_VALID("parent_shas") OR "parent_shas" IS NULL)), "author_name" varchar(255) NOT NULL, "author_email" varchar(320) NOT NULL, "committer_name" varchar(255) NOT NULL, "committer_email" varchar(320) NOT NULL, "authored_at" datetime NOT NULL, "committed_at" datetime NOT NULL, "message" text NOT NULL, "changed_files" text NOT NULL CHECK ((JSON_VALID("changed_files") OR "changed_files" IS NULL)), "metadata_sha256" varchar(64) NOT NULL, "corrects_commit_id" char(32) NULL REFERENCES "workflow_commit" ("id") DEFERRABLE INITIALLY DEFERRED, "repository_id" char(32) NOT NULL REFERENCES "workflow_repository" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create constraint wf_project_one_owner on model project
--
CREATE TABLE "new__workflow_project" ("id" char(32) NOT NULL PRIMARY KEY, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "name" varchar(160) NOT NULL, "slug" varchar(160) NOT NULL, "description" text NOT NULL, "owner_key" varchar(64) NULL, "archived" bool NOT NULL, "owner_user_id" integer NULL REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "wf_project_one_owner" CHECK ((("owner_key" IS NULL AND "owner_user_id" IS NOT NULL) OR ("owner_key" IS NOT NULL AND "owner_user_id" IS NULL))));
INSERT INTO "new__workflow_project" ("id", "created_at", "updated_at", "name", "slug", "description", "owner_key", "archived", "owner_user_id") SELECT "id", "created_at", "updated_at", "name", "slug", "description", "owner_key", "archived", "owner_user_id" FROM "workflow_project";
DROP TABLE "workflow_project";
ALTER TABLE "new__workflow_project" RENAME TO "workflow_project";
CREATE INDEX "workflow_repository_project_id_86a11927" ON "workflow_repository" ("project_id");
CREATE INDEX "workflow_commit_corrects_commit_id_48949055" ON "workflow_commit" ("corrects_commit_id");
CREATE INDEX "workflow_commit_repository_id_2a020a2f" ON "workflow_commit" ("repository_id");
CREATE INDEX "workflow_project_slug_35920307" ON "workflow_project" ("slug");
CREATE INDEX "workflow_project_owner_user_id_33462d6e" ON "workflow_project" ("owner_user_id");
--
-- Create constraint wf_project_user_slug on model project
--
CREATE UNIQUE INDEX "wf_project_user_slug" ON "workflow_project" ("owner_user_id", "slug") WHERE "owner_user_id" IS NOT NULL;
--
-- Create constraint wf_project_key_slug on model project
--
CREATE UNIQUE INDEX "wf_project_key_slug" ON "workflow_project" ("owner_key", "slug") WHERE "owner_key" IS NOT NULL;
--
-- Create constraint wf_repository_project_name on model repository
--
CREATE TABLE "new__workflow_repository" ("id" char(32) NOT NULL PRIMARY KEY, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "name" varchar(160) NOT NULL, "kind" varchar(10) NOT NULL, "canonical_path" text NOT NULL, "path_key" varchar(64) NOT NULL UNIQUE, "default_branch" varchar(255) NOT NULL, "manifest_path" varchar(512) NULL, "manifest_sha256" varchar(64) NULL, "registration_status" varchar(10) NOT NULL, "validation_error" text NOT NULL, "last_scanned_at" datetime NULL, "project_id" char(32) NOT NULL REFERENCES "workflow_project" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "wf_repository_project_name" UNIQUE ("project_id", "name"));
INSERT INTO "new__workflow_repository" ("id", "created_at", "updated_at", "name", "kind", "canonical_path", "path_key", "default_branch", "manifest_path", "manifest_sha256", "registration_status", "validation_error", "last_scanned_at", "project_id") SELECT "id", "created_at", "updated_at", "name", "kind", "canonical_path", "path_key", "default_branch", "manifest_path", "manifest_sha256", "registration_status", "validation_error", "last_scanned_at", "project_id" FROM "workflow_repository";
DROP TABLE "workflow_repository";
ALTER TABLE "new__workflow_repository" RENAME TO "workflow_repository";
CREATE INDEX "workflow_repository_project_id_86a11927" ON "workflow_repository" ("project_id");
--
-- Create constraint wf_commit_repository_sha on model commit
--
CREATE TABLE "new__workflow_commit" ("id" char(32) NOT NULL PRIMARY KEY, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "sha" varchar(64) NOT NULL, "parent_shas" text NOT NULL CHECK ((JSON_VALID("parent_shas") OR "parent_shas" IS NULL)), "author_name" varchar(255) NOT NULL, "author_email" varchar(320) NOT NULL, "committer_name" varchar(255) NOT NULL, "committer_email" varchar(320) NOT NULL, "authored_at" datetime NOT NULL, "committed_at" datetime NOT NULL, "message" text NOT NULL, "changed_files" text NOT NULL CHECK ((JSON_VALID("changed_files") OR "changed_files" IS NULL)), "metadata_sha256" varchar(64) NOT NULL, "repository_id" char(32) NOT NULL REFERENCES "workflow_repository" ("id") DEFERRABLE INITIALLY DEFERRED, "corrects_commit_id" char(32) NULL REFERENCES "workflow_commit" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "wf_commit_repository_sha" UNIQUE ("repository_id", "sha"));
INSERT INTO "new__workflow_commit" ("id", "created_at", "updated_at", "sha", "parent_shas", "author_name", "author_email", "committer_name", "committer_email", "authored_at", "committed_at", "message", "changed_files", "metadata_sha256", "corrects_commit_id", "repository_id") SELECT "id", "created_at", "updated_at", "sha", "parent_shas", "author_name", "author_email", "committer_name", "committer_email", "authored_at", "committed_at", "message", "changed_files", "metadata_sha256", "corrects_commit_id", "repository_id" FROM "workflow_commit";
DROP TABLE "workflow_commit";
ALTER TABLE "new__workflow_commit" RENAME TO "workflow_commit";
CREATE INDEX "workflow_commit_repository_id_2a020a2f" ON "workflow_commit" ("repository_id");
CREATE INDEX "workflow_commit_corrects_commit_id_48949055" ON "workflow_commit" ("corrects_commit_id");
--
-- Create constraint wf_commit_not_own_correction on model commit
--
CREATE TABLE "new__workflow_commit" ("id" char(32) NOT NULL PRIMARY KEY, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "sha" varchar(64) NOT NULL, "parent_shas" text NOT NULL CHECK ((JSON_VALID("parent_shas") OR "parent_shas" IS NULL)), "author_name" varchar(255) NOT NULL, "author_email" varchar(320) NOT NULL, "committer_name" varchar(255) NOT NULL, "committer_email" varchar(320) NOT NULL, "authored_at" datetime NOT NULL, "committed_at" datetime NOT NULL, "message" text NOT NULL, "changed_files" text NOT NULL CHECK ((JSON_VALID("changed_files") OR "changed_files" IS NULL)), "metadata_sha256" varchar(64) NOT NULL, "repository_id" char(32) NOT NULL REFERENCES "workflow_repository" ("id") DEFERRABLE INITIALLY DEFERRED, "corrects_commit_id" char(32) NULL REFERENCES "workflow_commit" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "wf_commit_repository_sha" UNIQUE ("repository_id", "sha"), CONSTRAINT "wf_commit_not_own_correction" CHECK (NOT ("id" = ("corrects_commit_id") AND "corrects_commit_id" IS NOT NULL)));
INSERT INTO "new__workflow_commit" ("id", "created_at", "updated_at", "sha", "parent_shas", "author_name", "author_email", "committer_name", "committer_email", "authored_at", "committed_at", "message", "changed_files", "metadata_sha256", "corrects_commit_id", "repository_id") SELECT "id", "created_at", "updated_at", "sha", "parent_shas", "author_name", "author_email", "committer_name", "committer_email", "authored_at", "committed_at", "message", "changed_files", "metadata_sha256", "corrects_commit_id", "repository_id" FROM "workflow_commit";
DROP TABLE "workflow_commit";
ALTER TABLE "new__workflow_commit" RENAME TO "workflow_commit";
CREATE INDEX "workflow_commit_repository_id_2a020a2f" ON "workflow_commit" ("repository_id");
CREATE INDEX "workflow_commit_corrects_commit_id_48949055" ON "workflow_commit" ("corrects_commit_id");
COMMIT;
