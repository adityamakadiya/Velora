import {
  pgTable,
  uuid,
  varchar,
  text,
  jsonb,
  timestamp,
  boolean,
  decimal,
} from 'drizzle-orm/pg-core';
import { companies } from './companies';

export const agentConfigs = pgTable('agent_configs', {
  id: uuid('id').defaultRandom().primaryKey(),
  companyId: uuid('company_id')
    .references(() => companies.id, { onDelete: 'cascade' })
    .notNull(),
  agentType: varchar('agent_type', { length: 50 }).notNull(),
  isActive: boolean('is_active').default(true),
  autoExecuteThreshold: decimal('auto_execute_threshold').default('0.9'),
  notifyThreshold: decimal('notify_threshold').default('0.7'),
  config: jsonb('config').$type<Record<string, unknown>>().default({}),
  createdAt: timestamp('created_at', { withTimezone: true }).defaultNow(),
});

export const agentTasks = pgTable('agent_tasks', {
  id: uuid('id').defaultRandom().primaryKey(),
  companyId: uuid('company_id')
    .references(() => companies.id, { onDelete: 'cascade' })
    .notNull(),
  agentType: varchar('agent_type', { length: 50 }).notNull(),
  taskType: varchar('task_type', { length: 100 }).notNull(),
  inputData: jsonb('input_data').$type<Record<string, unknown>>().default({}),
  outputData: jsonb('output_data').$type<Record<string, unknown>>(),
  confidence: decimal('confidence'),
  status: varchar('status', { length: 20 }).default('queued'),
  errorMessage: text('error_message'),
  createdAt: timestamp('created_at', { withTimezone: true }).defaultNow(),
  startedAt: timestamp('started_at', { withTimezone: true }),
  completedAt: timestamp('completed_at', { withTimezone: true }),
});
