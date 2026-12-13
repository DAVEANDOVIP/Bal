CREATE TABLE "walk_presence" (
	"role" text PRIMARY KEY,
	"x" real NOT NULL,
	"z" real NOT NULL,
	"offering" text NOT NULL,
	"lit" boolean NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL
);
