import React, { useState } from 'react';
import { Header } from '../components/Header';
import { Footer } from '../components/Footer';
import { DpdpModal } from '../components/DpdpModal';
import { ProfileCard } from '../components/ProfileCard';
import { useLang, t } from '../i18n';

export default function ProfilePage() {
  const [lang] = useLang();
  const [isPrivacyOpen, setIsPrivacyOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col">
      <Header onOpenPrivacy={() => setIsPrivacyOpen(true)} />

      <main id="main-content" className="grow max-w-3xl w-full mx-auto px-4 sm:px-6 pt-10 sm:pt-12 pb-16">
        <p className="text-xs font-bold uppercase tracking-[0.14em] text-brand-700 mb-2">Account</p>
        <h1 className="text-3xl sm:text-4xl font-bold tracking-[-0.03em] text-slate-950">
          {t(lang, 'profile.title')}
        </h1>
        <p className="text-base text-slate-600 mt-2 mb-7 max-w-2xl">
          {t(lang, 'profile.sub')}
        </p>

        <ProfileCard />
      </main>

      <DpdpModal
        isOpen={isPrivacyOpen}
        onClose={() => setIsPrivacyOpen(false)}
        noticeText={''}
      />

      <Footer />
    </div>
  );
}
