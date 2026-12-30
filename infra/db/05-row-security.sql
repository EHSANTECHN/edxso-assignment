BEGIN;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='edxso_auth_owner') THEN CREATE ROLE edxso_auth_owner NOLOGIN BYPASSRLS; END IF; END $$;
GRANT USAGE, CREATE ON SCHEMA public TO edxso_auth_owner;
GRANT SELECT ON users, wallets, sessions TO edxso_auth_owner;
GRANT INSERT (username,password_hash) ON users TO edxso_auth_owner;
GRANT INSERT (user_id) ON wallets TO edxso_auth_owner;
GRANT INSERT, DELETE ON sessions TO edxso_auth_owner;
CREATE OR REPLACE FUNCTION public.auth_register(p_username text,p_hash text)
RETURNS TABLE(user_id uuid,username text,balance integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
DECLARE new_id uuid;
BEGIN
 INSERT INTO public.users(username,password_hash) VALUES(p_username,p_hash) RETURNING id INTO new_id;
 INSERT INTO public.wallets(user_id) VALUES(new_id);
 RETURN QUERY SELECT new_id,p_username,10;
END $$;
CREATE OR REPLACE FUNCTION public.auth_lookup(p_username text)
RETURNS TABLE(id uuid,password_hash text)
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
 SELECT u.id,u.password_hash FROM public.users u WHERE u.username=p_username
$$;
CREATE OR REPLACE FUNCTION public.auth_start_session(p_user_id uuid,p_hash text)
RETURNS TABLE(expires_at timestamptz)
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
 INSERT INTO public.sessions AS s(token_hash,user_id,expires_at)
 VALUES(p_hash,p_user_id,now()+interval '8 hours') RETURNING s.expires_at
$$;
CREATE OR REPLACE FUNCTION public.auth_resolve_session(p_hash text)
RETURNS TABLE(id uuid,username text,role text,balance integer,reserved_credits integer)
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
 SELECT u.id,u.username,u.role,w.balance,w.reserved_credits
 FROM public.sessions s JOIN public.users u ON u.id=s.user_id JOIN public.wallets w ON w.user_id=u.id
 WHERE s.token_hash=p_hash AND s.expires_at>now()
$$;
CREATE OR REPLACE FUNCTION public.auth_end_session(p_hash text)
RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
 DELETE FROM public.sessions WHERE token_hash=p_hash
$$;
ALTER FUNCTION public.auth_register(text,text) OWNER TO edxso_auth_owner;
ALTER FUNCTION public.auth_lookup(text) OWNER TO edxso_auth_owner;
ALTER FUNCTION public.auth_start_session(uuid,text) OWNER TO edxso_auth_owner;
ALTER FUNCTION public.auth_resolve_session(text) OWNER TO edxso_auth_owner;
ALTER FUNCTION public.auth_end_session(text) OWNER TO edxso_auth_owner;
REVOKE CREATE ON SCHEMA public FROM edxso_auth_owner;
REVOKE ALL ON FUNCTION public.auth_register(text,text),public.auth_lookup(text),public.auth_start_session(uuid,text),public.auth_resolve_session(text),public.auth_end_session(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.auth_register(text,text),public.auth_lookup(text),public.auth_start_session(uuid,text),public.auth_resolve_session(text),public.auth_end_session(text) TO edxso_app;
REVOKE ALL ON users,sessions,wallets,generation_jobs,credit_events FROM edxso_app;
REVOKE INSERT(username,password_hash),UPDATE(password_hash) ON users FROM edxso_app;
REVOKE INSERT(user_id),UPDATE(balance,reserved_credits) ON wallets FROM edxso_app;
GRANT SELECT,UPDATE(reserved_credits) ON wallets TO edxso_app;
GRANT SELECT,INSERT ON generation_jobs,credit_events TO edxso_app;
GRANT CONNECT ON DATABASE edxso TO edxso_worker;
GRANT USAGE ON SCHEMA public TO edxso_worker;
GRANT SELECT,UPDATE ON wallets,generation_jobs TO edxso_worker;
GRANT SELECT,INSERT ON credit_events TO edxso_worker;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE wallets ENABLE ROW LEVEL SECURITY;
ALTER TABLE generation_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE credit_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS wallet_owner ON wallets;
CREATE POLICY wallet_owner ON wallets TO edxso_app
 USING(user_id=nullif(current_setting('app.user_id',true),'')::uuid)
 WITH CHECK(user_id=nullif(current_setting('app.user_id',true),'')::uuid);
DROP POLICY IF EXISTS job_owner ON generation_jobs;
CREATE POLICY job_owner ON generation_jobs TO edxso_app
 USING(user_id=nullif(current_setting('app.user_id',true),'')::uuid)
 WITH CHECK(user_id=nullif(current_setting('app.user_id',true),'')::uuid);
DROP POLICY IF EXISTS event_owner_read ON credit_events;
CREATE POLICY event_owner_read ON credit_events FOR SELECT TO edxso_app
 USING(EXISTS(SELECT 1 FROM generation_jobs j WHERE j.id=job_id AND j.user_id=nullif(current_setting('app.user_id',true),'')::uuid));
DROP POLICY IF EXISTS event_owner_reserve ON credit_events;
CREATE POLICY event_owner_reserve ON credit_events FOR INSERT TO edxso_app
 WITH CHECK(kind='reserved' AND EXISTS(SELECT 1 FROM generation_jobs j WHERE j.id=job_id AND j.user_id=nullif(current_setting('app.user_id',true),'')::uuid));
COMMIT;
