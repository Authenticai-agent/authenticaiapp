-- 0006: Close tables that anyone with the project's public API key could read
-- and write, and clean up items flagged by the Supabase database linter.
--
-- Safe for the backend: it uses the secret (service role) key, which bypasses
-- RLS. Enabling RLS with no policy for anon/authenticated means the public
-- REST/GraphQL API returns nothing for these tables.
--
-- Rollback for any table: ALTER TABLE public.<table> DISABLE ROW LEVEL SECURITY;

BEGIN;

-- 1. Enable RLS on every public table that had it off (linter 0013, 0007).
ALTER TABLE public.appointment_reminders      ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.biometric_readings         ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.coaching_sessions          ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.detailed_symptoms          ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.feedback                   ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.health_goals               ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.lung_function_readings     ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.medication_doses           ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.medications                ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.pollution_defense_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.pollution_defense_symptoms ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.saved_locations            ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_profiles              ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.wellness_checkins          ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.wellness_reports           ENABLE ROW LEVEL SECURITY;

-- 2. Drop the duplicate index on saved_locations (linter 0009).
--    idx_saved_locations_is_primary covers the same (user_id, is_primary).
DROP INDEX IF EXISTS public.idx_saved_locations_primary;

-- 3. Pin search_path on trigger functions (linter 0011). Looked up by name
--    so the statement works whatever their argument lists are.
DO $$
DECLARE fn regprocedure;
BEGIN
  FOR fn IN
    SELECT p.oid::regprocedure FROM pg_proc p
    JOIN pg_namespace n ON n.oid = p.pronamespace
    WHERE n.nspname = 'public' AND p.proname IN (
      'cleanup_old_wellness_reports', 'update_feedback_updated_at',
      'update_updated_at_column', 'update_user_metrics_timestamp',
      'update_wellness_correlations_timestamp')
  LOOP
    EXECUTE format('ALTER FUNCTION %s SET search_path = public, pg_temp', fn);
  END LOOP;
END $$;

COMMIT;
