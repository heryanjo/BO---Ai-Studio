CREATE TABLE jobs (owner TEXT NOT NULL, id TEXT NOT NULL, prompt TEXT NOT NULL, ratio TEXT NOT NULL, resolution TEXT NOT NULL, duration INTEGER NOT NULL, created INTEGER NOT NULL, PRIMARY KEY(owner,id));
--> statement-breakpoint
CREATE INDEX jobs_recent ON jobs(owner,created DESC);
--> statement-breakpoint
CREATE TABLE prompts (owner TEXT NOT NULL, id TEXT NOT NULL, title TEXT NOT NULL, category TEXT NOT NULL, body TEXT NOT NULL, updated INTEGER NOT NULL, PRIMARY KEY(owner,id));
