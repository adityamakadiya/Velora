import {
  pgTable,
  uuid,
  varchar,
  text,
  jsonb,
  timestamp,
  boolean,
} from 'drizzle-orm/pg-core';

export const companies = pgTable('companies', {
  id: uuid('id').defaultRandom().primaryKey(),
  name: varchar('name', { length: 255 }).notNull(),
  industry: varchar('industry', { length: 100 }),
  stage: varchar('stage', { length: 50 }),
  description: text('description'),
  website: varchar('website', { length: 500 }),
  createdAt: timestamp('created_at', { withTimezone: true }).defaultNow(),
  updatedAt: timestamp('updated_at', { withTimezone: true }).defaultNow(),
});

export const companyBrand = pgTable('company_brand', {
  id: uuid('id').defaultRandom().primaryKey(),
  companyId: uuid('company_id')
    .references(() => companies.id, { onDelete: 'cascade' })
    .notNull()
    .unique(),
  voiceTone: varchar('voice_tone', { length: 50 }).default('professional'),
  voiceDescription: text('voice_description'),
  values: jsonb('values').$type<string[]>().default([]),
  prohibitedWords: jsonb('prohibited_words').$type<string[]>().default([]),
  prohibitedTopics: jsonb('prohibited_topics').$type<string[]>().default([]),
  targetAudience: jsonb('target_audience').$type<Record<string, unknown>>().default({}),
  competitors: jsonb('competitors').$type<Record<string, unknown>[]>().default([]),
});

export const companyProducts = pgTable('company_products', {
  id: uuid('id').defaultRandom().primaryKey(),
  companyId: uuid('company_id')
    .references(() => companies.id, { onDelete: 'cascade' })
    .notNull(),
  name: varchar('name', { length: 255 }).notNull(),
  description: text('description'),
  pricing: jsonb('pricing').$type<Record<string, unknown>>(),
  features: jsonb('features').$type<string[]>().default([]),
  uniqueSellingPoints: jsonb('unique_selling_points').$type<string[]>().default([]),
  createdAt: timestamp('created_at', { withTimezone: true }).defaultNow(),
});

export const companyGoals = pgTable('company_goals', {
  id: uuid('id').defaultRandom().primaryKey(),
  companyId: uuid('company_id')
    .references(() => companies.id, { onDelete: 'cascade' })
    .notNull(),
  title: varchar('title', { length: 500 }).notNull(),
  description: text('description'),
  metricName: varchar('metric_name', { length: 255 }),
  metricTarget: varchar('metric_target', { length: 50 }),
  metricCurrent: varchar('metric_current', { length: 50 }),
  quarter: varchar('quarter', { length: 10 }),
  status: varchar('status', { length: 20 }).default('active'),
  createdAt: timestamp('created_at', { withTimezone: true }).defaultNow(),
});
