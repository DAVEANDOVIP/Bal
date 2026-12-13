import { boolean, pgTable, real, text, timestamp } from "drizzle-orm/pg-core";

export const presence = pgTable("walk_presence", {
  role: text().primaryKey(),
  x: real().notNull(),
  z: real().notNull(),
  yaw: real().notNull().default(0),
  motion: text().notNull().default("idle"),
  offering: text().notNull(),
  lit: boolean().notNull(),
  updatedAt: timestamp("updated_at", { withTimezone: true }).defaultNow().notNull(),
});
