'use client';



import { useState } from 'react';
import { useRouter } from 'next/navigation';
import api from '@/lib/api';
import { Eye, EyeOff, ShieldCheck, Loader2 } from 'lucide-react';

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const body = new URLSearchParams();
      body.set('username', email);
      body.set('password', password);

      const res = await api.post('/token', body, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
      });
      if (res.data.access_token) {
        localStorage.setItem('accessToken', res.data.access_token);
        // Also set cookie if auth.ts expects it, though auth.ts sets it inside setToken.
        // Better: use setToken from auth.ts if accessible, or just set raw for now to match key.
        document.cookie = `token=${res.data.access_token}; path=/; max-age=86400; samesite=strict`;
        router.push('/dashboard');
      }
    } catch {
      setError('Invalid credentials');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden flex items-center justify-center bg-[#f4f1ea] px-4">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 opacity-80"
        style={{
          backgroundImage:
            'radial-gradient(circle at 15% 18%, rgba(242,107,29,.16), transparent 25%), radial-gradient(circle at 86% 82%, rgba(31,79,214,.13), transparent 28%), linear-gradient(135deg, rgba(255,255,255,.7), transparent 48%), repeating-linear-gradient(0deg, rgba(20,20,20,.025) 0, rgba(20,20,20,.025) 1px, transparent 1px, transparent 4px)',
        }}
      />
      <div aria-hidden="true" className="pointer-events-none absolute -left-24 top-24 h-64 w-64 rounded-full bg-[#f26b1d]/10 blur-3xl" />
      <div aria-hidden="true" className="pointer-events-none absolute -right-20 bottom-16 h-72 w-72 rounded-full bg-[#1f4fd6]/10 blur-3xl" />
      <div className="relative z-10 w-full max-w-[360px] bg-[rgba(251,250,246,.9)] border border-[rgba(20,20,20,.12)] rounded shadow-[0_20px_70px_rgba(58,44,28,.14)] p-8 backdrop-blur-sm">
        <div className="flex flex-col items-center mb-6">
          <ShieldCheck className="text-[var(--terminal-orange)] w-10 h-10 mb-2" />
          <h1 className="text-xl font-bold text-[var(--terminal-gray-900)]">Sign In</h1>
          <p className="text-xs text-[var(--terminal-gray-600)]">TradeLikeWhale</p>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-100 text-red-700 text-xs rounded">
            {error}
          </div>
        )}

        <form onSubmit={handleLogin} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-[var(--terminal-gray-600)] mb-1">User ID</label>
            <input
              type="text"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full h-8 px-2 border border-[var(--terminal-gray-300)] rounded text-sm focus:border-[var(--terminal-orange)] focus:ring-1 focus:ring-[var(--terminal-orange)] outline-none transition-colors"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-[var(--terminal-gray-600)] mb-1">Password</label>
            <div className="relative">
              <input
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full h-8 pl-2 pr-9 border border-[var(--terminal-gray-300)] rounded text-sm focus:border-[var(--terminal-orange)] focus:ring-1 focus:ring-[var(--terminal-orange)] outline-none transition-colors"
              />
              <button
                type="button"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                title={showPassword ? 'Hide password' : 'Show password'}
                onClick={() => setShowPassword((visible) => !visible)}
                className="absolute right-0 top-0 flex h-8 w-8 items-center justify-center text-[var(--terminal-gray-600)] hover:text-[var(--terminal-gray-900)]"
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full h-8 bg-[var(--terminal-orange)] hover:bg-[var(--terminal-orange-hover)] text-white text-sm font-bold rounded shadow-sm flex items-center justify-center gap-2 transition-colors disabled:opacity-50"
          >
            {loading ? <Loader2 size={14} className="animate-spin" /> : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  );
}
