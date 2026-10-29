# Supabase Authentication Setup Guide

## 1. Create a Supabase Project

1. Go to [supabase.com](https://supabase.com)
2. Sign up or log in
3. Click "New Project"
4. Fill in the project details:
   - Name: `KitaBicara` (or your preferred name)
   - Database Password: Generate a strong password and save it
   - Region: Choose the closest region to your users
5. Click "Create new project"
6. Wait for the project to be provisioned (usually takes 1-2 minutes)

## 2. Get Your Supabase Credentials

1. Once your project is ready, go to the **Settings** tab
2. Navigate to **API** section
3. Copy the following values:
   - **Project URL**: Found under "Project API keys"
   - **anon/public key**: Found under "Project API keys" (the one labeled "public")

## 3. Configure Environment Variables

1. In your project root, create or update the `.env.local` file:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=your-supabase-project-url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key
```

Replace the placeholder values with your actual Supabase credentials.

2. Alternatively, copy the `.env.example` file and rename it to `.env.local`:

```bash
cp .env.example .env.local
```

Then edit `.env.local` with your actual credentials.

## 4. Configure Supabase Authentication

1. In your Supabase dashboard, go to **Authentication** > **Providers**
2. Enable **Email** provider (it should be enabled by default)
3. Configure email settings if needed:
   - Enable email confirmation (optional for development)
   - Set up email templates (optional)

## 5. Create a User Table (Optional - for storing additional user data)

If you want to store additional user information beyond what Supabase Auth provides:

1. Go to **SQL Editor** in your Supabase dashboard
2. Run the following SQL:

```sql
-- Create a profiles table
create table profiles (
  id uuid references auth.users not null primary key,
  email text,
  full_name text,
  created_at timestamp with time zone default timezone('utc'::text, now()) not null
);

-- Set up Row Level Security (RLS)
alter table profiles enable row level security;

-- Create a policy to allow users to view their own profile
create policy "Users can view own profile"
  on profiles for select
  using (auth.uid() = id);

-- Create a policy to allow users to update their own profile
create policy "Users can update own profile"
  on profiles for update
  using (auth.uid() = id);

-- Create a trigger to automatically create a profile when a user signs up
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id, email, full_name)
  values (new.id, new.email, new.raw_user_meta_data->>'name');
  return new;
end;
$$ language plpgsql security definer;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();
```

## 6. Test the Authentication

1. Restart your development server:

```bash
npm run dev
```

2. Navigate to `http://localhost:3000/auth`
3. Try to sign up with a new email and password
4. Check your email for a confirmation link (if email confirmation is enabled)
5. After confirming, you should be redirected to the dashboard

## 7. Security Notes

- **Never commit `.env.local` to version control** - it's already in `.gitignore`
- The `anon` key is safe to use in client-side code as it has limited permissions
- Always use Row Level Security (RLS) in Supabase to protect your data
- For production, consider:
  - Enabling email confirmation
  - Setting up custom email templates
  - Configuring additional authentication providers (Google, GitHub, etc.)

## 8. Next Steps

Once authentication is working, you can:

1. Protect additional routes using the `ProtectedRoute` component
2. Store user-specific data in Supabase
3. Integrate with your existing backend API
4. Add features like password reset, email verification, etc.

## Troubleshooting

**Issue: "Invalid JWT" error**
- Make sure your `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` are correct
- Check that your Supabase project is active and not paused

**Issue: Sign up not working**
- Check that Email provider is enabled in Supabase Auth settings
- Check the browser console for error messages
- Verify network requests in browser DevTools

**Issue: Redirect not working after login**
- Check that the `router.push('/dashboard')` in the auth page is correct
- Ensure the dashboard route exists
