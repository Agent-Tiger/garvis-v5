"use client";

import { useState, useEffect } from "react";
import { VoiceInterface } from "@/components/voice/VoiceInterface";
import { OnboardingModal } from "@/components/onboarding/OnboardingModal";

export default function ChatPage() {
  const [showOnboarding, setShowOnboarding] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("garvis_onboarding_complete")) {
      setShowOnboarding(true);
    }
  }, []);

  return (
    <main className="h-full w-full" style={{ background: "var(--bg)" }}>
      <VoiceInterface />
      {showOnboarding && (
        <OnboardingModal onComplete={() => setShowOnboarding(false)} />
      )}
    </main>
  );
}
