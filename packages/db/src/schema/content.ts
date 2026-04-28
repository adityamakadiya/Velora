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

export const content = pgTable('content', {
  id: uuid('id').defaultRandom().primaryKey(),
  companyId: uuid('company_id')
    .references(() => companies.id, { onDelete: 'cascade' })
    .notNull(),
  agentType: varchar('agent_type', { length: 50 }).notNull(),
  contentType: varchar('content_type', { length: 50 }).notNull(),
  title: varchar('title', { length: 500 }),
  body: text('body').notNull(),
  metadata: jsonb('metadata').$type<Record<string, unknown>>().default({}),
  qaScore: jsonb('qa_score').$type<Record<string, unknown>>(),
  confidence: decimal('confidence'),
  status: varchar('status', { length: 20 }).default('draft'),
  publishedAt: timestamp('published_at', { withTimezone: true }),
  performanceData: jsonb('performance_data').$type<Record<string, unknown>>(),
  createdAt: timestamp('created_at', { withTimezone: true }).defaultNow(),
});
