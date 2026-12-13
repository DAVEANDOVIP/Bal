ALTER TABLE "walk_presence" ADD COLUMN "yaw" real DEFAULT 0 NOT NULL;--> statement-breakpoint
ALTER TABLE "walk_presence" ADD COLUMN "motion" text DEFAULT 'idle' NOT NULL;