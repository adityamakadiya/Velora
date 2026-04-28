import {
  pgTable,
  uuid,
  varchar,
  decimal,
  timestamp,
  index,
} from 'drizzle-orm/pg-core';
import { companies } from './companies';

export const metrics = pgTable(
  'metrics',
  {
    id: uuid('id').defaultRandom().primaryKey(),
    companyId: uuid('company_id')
      .references(() => companies.id, { onDelete: 'cascade' })
      .notNull(),
    metricName: varchar('metric_name', { length: 100 }).notNull(),
    metricValue: decimal('metric_value').notNull(),
    source: varchar('source', { length: 50 }),
    recordedAt: timestamp('recorded_at', { withTimezone: true }).defaultNow(),
  },
  (table) => [
    index('idx_metrics_company_name_time').on(
      table.companyId,
      table.metricName,
      table.recordedAt,
    ),
  ],
);
