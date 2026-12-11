\set ON_ERROR_STOP on

DO $migration$
BEGIN
    LOCK TABLE public.questions IN ACCESS EXCLUSIVE MODE;

    IF EXISTS (
        SELECT 1
        FROM pg_catalog.pg_attribute
        WHERE attrelid = 'public.questions'::regclass
          AND attname = 'category'
          AND atttypid <> 'integer'::regtype
    ) THEN
        ALTER TABLE public.questions
            ALTER COLUMN category TYPE integer USING category::integer;
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_constraint
        WHERE conrelid = 'public.questions'::regclass
          AND conname = 'category'
    ) THEN
        ALTER TABLE public.questions
            ADD CONSTRAINT category
            FOREIGN KEY (category) REFERENCES public.categories (id)
            ON UPDATE CASCADE ON DELETE SET NULL;
    END IF;
END;
$migration$;
