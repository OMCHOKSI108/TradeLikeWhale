'use client';



import { useState } from 'react';
import { useRouter } from 'next/navigation';
import api from '@/lib/api';
import { ShieldCheck, Loader2 } from 'lucide-react';

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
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
    <div className="min-h-screen flex items-center justify-center bg-[var(--terminal-gray-50)]">
      <div className="w-full max-w-[360px] bg-[var(--card)] border border-[var(--terminal-gray-200)] rounded shadow-sm p-8">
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
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full h-8 px-2 border border-[var(--terminal-gray-300)] rounded text-sm focus:border-[var(--terminal-orange)] focus:ring-1 focus:ring-[var(--terminal-orange)] outline-none transition-colors"
            />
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
