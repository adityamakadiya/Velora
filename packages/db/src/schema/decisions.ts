import {
  pgTable,
  uuid,
  varchar,
  text,
  jsonb,
  timestamp,
  decimal,
} from 'drizzle-orm/pg-core';
import { companies } from './companies';

export const decisions = pgTable('decisions', {
  id: uuid('id').defaultRandom().primaryKey(),
  companyId: uuid('company_id')
    .references(() => companies.id, { onDelete: 'cascade' })
    .notNull(),
  agentType: varchar('agent_type', { length: 50 }).notNull(),
  title: varchar('title', { length: 500 }).notNull(),
  context: text('context'),
  options: jsonb('options').$type<Record<string, unknown>[]>(),
  chosenOption: text('chosen_option'),
  reasoning: text('reasoning'),
  confidence: decimal('confidence'),
  status: varchar('status', { length: 20 }).default('pending'),
  decidedBy: varchar('decided_by', { length: 50 }),
  outcome: text('outcome'),
  createdAt: timestamp('created_at', { withTimezone: true }).defaultNow(),
  decidedAt: timestamp('decided_at', { withTimezone: true }),
});

export const briefings = pgTable('briefings', {
  id: uuid('id').defaultRandom().primaryKey(),
  companyId: uuid('company_id')
    .references(() => companies.id, { onDelete: 'cascade' })
    .notNull(),
  date: varchar('date', { length: 10 }).notNull(),
  content: jsonb('content').$type<Record<string, unknown>>().default({}),
  summary: text('summary'),
  decisionCount: varchar('decision_count', { length: 10 }).default('0'),
  createdAt: timestamp('created_at', { withTimezone: true }).defaultNow(),
});
