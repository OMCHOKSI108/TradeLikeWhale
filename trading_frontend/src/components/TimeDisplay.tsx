'use client';

import React, { useState, useEffect } from 'react';

export default function TimeDisplay() {
  const [time, setTime] = useState<string>('');
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    const updateTime = () => {
      setTime(new Date().toLocaleTimeString());
    };
    
    updateTime();
    const interval = setInterval(updateTime, 1000);
    
    return () => clearInterval(interval);
  }, []);

  // Return placeholder during SSR to prevent hydration mismatch
  if (!mounted) {
    return <div className="text-sm text-gray-300">--:--:--</div>;
  }

  return <div className="text-sm text-gray-300">{time}</div>;
}
