import Link from "next/link";

export const metadata = {
  title: "Privacy Policy — Garvis",
  description: "Garvis Privacy Policy: how we collect, use, and protect your data.",
};

export default function PrivacyPage() {
  return (
    <div style={{ background: "var(--bg)", color: "var(--text)", minHeight: "100vh" }}>
      {/* Minimal header */}
      <header
        style={{
          borderBottom: "1px solid var(--border)",
          padding: "1rem 2rem",
          display: "flex",
          alignItems: "center",
          gap: "0.75rem",
        }}
      >
        <Link href="/" style={{ display: "flex", alignItems: "center", gap: "0.5rem", textDecoration: "none" }}>
          <img src="/logo.png" alt="Garvis" style={{ width: "24px", height: "24px" }} />
          <span style={{ fontFamily: "'Instrument Serif', serif", fontSize: "1.2rem", color: "var(--text)" }}>
            Garvis
          </span>
        </Link>
      </header>

      <main style={{ maxWidth: "800px", margin: "0 auto", padding: "3rem 2rem 5rem" }}>
        <h1
          style={{
            fontFamily: "'Instrument Serif', serif",
            fontSize: "2.25rem",
            fontWeight: 400,
            marginBottom: "0.5rem",
          }}
        >
          Privacy Policy
        </h1>
        <p style={{ color: "var(--text3)", fontSize: "0.875rem", marginBottom: "2.5rem" }}>
          Effective date: March 22, 2026 &nbsp;|&nbsp; Last updated: March 22, 2026
        </p>

        <Section title="1. Introduction">
          <p>
            Welcome to Garvis ("Garvis," "we," "us," or "our"). Garvis is a voice-first AI companion that helps
            you learn, explore ideas, and get things done through natural conversation. This Privacy Policy
            explains what information we collect, why we collect it, how we use it, and what rights you have with
            respect to your information.
          </p>
          <p>
            By accessing or using Garvis (available at garvis-v5-4tu4-agent-tigers-projects.vercel.app, our
            mobile apps, or any related services collectively, the "Service"), you agree to the practices
            described in this Privacy Policy. If you do not agree, please do not use the Service.
          </p>
          <p>
            We take your privacy seriously. We collect only the data necessary to provide the Service, we do not
            sell your personal information, and we give you meaningful control over your data.
          </p>
        </Section>

        <Section title="2. Information We Collect">
          <SubSection title="2.1 Information You Provide Directly">
            <ul>
              <li>
                <strong>Account credentials.</strong> When you sign up via Google OAuth or email, we receive your
                name, email address, and profile photo URL from Google or Supabase.
              </li>
              <li>
                <strong>Voice recordings.</strong> Each time you activate the voice interface, your microphone
                audio is captured in your browser and transmitted to our backend for transcription. Voice audio
                is processed in real-time and is not stored permanently on our servers.
              </li>
              <li>
                <strong>Text queries.</strong> If you interact with Garvis via text (chat mode), the text you
                submit is processed as described below.
              </li>
              <li>
                <strong>Uploaded documents.</strong> If you use the document upload feature, the files you upload
                are stored and indexed so Garvis can answer questions about their contents.
              </li>
              <li>
                <strong>Feedback and support communications.</strong> If you contact us by email or through any
                feedback channel, we retain those communications.
              </li>
            </ul>
          </SubSection>

          <SubSection title="2.2 Information Collected Automatically">
            <ul>
              <li>
                <strong>Usage data.</strong> We log API request metadata (timestamp, endpoint, response time,
                HTTP status code, anonymized user ID) to monitor system health and diagnose errors. We do not log
                the content of voice or text queries in these operational logs.
              </li>
              <li>
                <strong>Session identifiers.</strong> A randomly generated UUID is stored in your browser's
                localStorage to identify your session and associate conversation history with you without
                requiring you to sign in for every request.
              </li>
              <li>
                <strong>Browser and device data.</strong> Standard web server logs may include your IP address,
                browser user-agent, and referring URL. This data is used for security monitoring and is retained
                for up to 30 days.
              </li>
            </ul>
          </SubSection>

          <SubSection title="2.3 Information from Third-Party Integrations">
            <p>
              Garvis offers optional integrations with third-party services. You must explicitly authorize each
              integration. We only request the minimum permissions necessary to provide the requested feature.
            </p>
            <ul>
              <li>
                <strong>Google Gmail.</strong> With your consent, we access your Gmail messages to answer
                email-related queries. We read email content only when you explicitly ask Garvis a question that
                requires it. We do not store email content beyond the current session.
              </li>
              <li>
                <strong>Google Calendar.</strong> With your consent, we access your calendar events to answer
                scheduling questions or help you create events. We read and write calendar data only upon your
                explicit request.
              </li>
              <li>
                <strong>Notion.</strong> With your consent, we access your Notion workspace to read and query
                pages relevant to your questions. We do not modify Notion content unless you explicitly ask us
                to.
              </li>
              <li>
                <strong>Slack.</strong> With your consent, we access your Slack workspace to search messages and
                channel history relevant to your queries. We do not post messages to Slack without your
                instruction.
              </li>
            </ul>
            <p>
              OAuth access tokens for these integrations are stored encrypted in our database and in a secure
              in-memory cache (Redis). Refresh tokens are used solely to maintain your authorized access and are
              never shared with third parties beyond the originating service (Google, Notion, or Slack).
            </p>
          </SubSection>

          <SubSection title="2.4 Conversation Memory">
            <p>
              Garvis maintains a short-term memory of recent conversation turns (stored in Redis with a rolling
              expiry of 24 hours) and a long-term semantic memory (stored as vector embeddings in a Qdrant
              database). The purpose of this memory is to provide continuity across sessions — so Garvis
              remembers context from prior conversations and can give you more relevant responses.
            </p>
            <p>
              Long-term memories are associated with your session UUID (not your email), stored as anonymized
              vector embeddings, and are not shared with other users.
            </p>
          </SubSection>
        </Section>

        <Section title="3. How We Use Your Information">
          <p>We use the information we collect to:</p>
          <ul>
            <li>
              <strong>Provide the Service.</strong> Transcribe your voice, generate AI responses, retrieve
              relevant information from your connected integrations, and play back synthesized speech.
            </li>
            <li>
              <strong>Personalize your experience.</strong> Store conversation context and user preferences so
              Garvis can give more relevant, context-aware responses over time.
            </li>
            <li>
              <strong>Operate and improve the Service.</strong> Monitor system health, diagnose errors, analyze
              usage patterns (in aggregate and anonymized form), and develop new features.
            </li>
            <li>
              <strong>Ensure security.</strong> Detect and prevent fraud, abuse, and unauthorized access to
              accounts and systems.
            </li>
            <li>
              <strong>Comply with legal obligations.</strong> Respond to lawful requests from courts or
              government authorities, enforce our Terms of Service, and protect the rights and safety of our
              users and the public.
            </li>
            <li>
              <strong>Communicate with you.</strong> Send service-related announcements, security alerts, and
              respond to your support inquiries. We do not send marketing emails without your opt-in consent.
            </li>
          </ul>
          <p>
            <strong>We do not sell your personal information</strong> to data brokers, advertisers, or any third
            parties. We do not use your personal data for advertising targeting.
          </p>
        </Section>

        <Section title="4. AI Processing and Third-Party AI Providers">
          <p>
            Garvis uses several AI service providers to power its core functionality. When you use Garvis, your
            inputs may be transmitted to these providers:
          </p>
          <ul>
            <li>
              <strong>Deepgram.</strong> Your voice audio is sent to Deepgram's speech-to-text API for
              transcription. Deepgram processes audio in real-time and does not store your audio beyond the
              transcription request. See{" "}
              <a href="https://deepgram.com/privacy" target="_blank" rel="noopener noreferrer">
                Deepgram's Privacy Policy
              </a>
              .
            </li>
            <li>
              <strong>Google Gemini.</strong> Your transcribed query (text) is sent to Google's Gemini API to
              generate a response. Google's data use policies for API usage apply. See{" "}
              <a href="https://ai.google.dev/terms" target="_blank" rel="noopener noreferrer">
                Google's Generative AI Terms
              </a>
              .
            </li>
            <li>
              <strong>Cartesia.</strong> Garvis's text response is sent to Cartesia's text-to-speech API to
              generate voice audio. See{" "}
              <a href="https://cartesia.ai/privacy" target="_blank" rel="noopener noreferrer">
                Cartesia's Privacy Policy
              </a>
              .
            </li>
            <li>
              <strong>Tavily / Exa.</strong> When you ask questions that benefit from web search, your query (or
              a reformulation of it) may be sent to Tavily or Exa's search APIs.
            </li>
            <li>
              <strong>OpenAI.</strong> Text embeddings for document search are generated via OpenAI's Embeddings
              API. Document text is transmitted to OpenAI solely for this purpose.
            </li>
          </ul>
          <p>
            We require each provider to maintain appropriate data security standards. We share only the minimum
            data necessary for each provider to perform their specific function.
          </p>
        </Section>

        <Section title="5. Data Storage and Security">
          <SubSection title="5.1 Where Your Data Is Stored">
            <ul>
              <li>
                <strong>Supabase (PostgreSQL).</strong> User account data, OAuth tokens, and conversation
                transcripts are stored in a Supabase-managed PostgreSQL database hosted on AWS.
              </li>
              <li>
                <strong>Qdrant.</strong> Document and conversation vector embeddings are stored in a Qdrant
                vector database.
              </li>
              <li>
                <strong>Upstash Redis.</strong> Short-term conversation context and OAuth token caches are stored
                in Upstash Redis (an in-memory store with configurable TTL). Data in Redis expires automatically.
              </li>
              <li>
                <strong>Railway.</strong> Our backend application runs on Railway's cloud infrastructure. Voice
                audio is processed transiently in RAM and never written to disk.
              </li>
              <li>
                <strong>Vercel.</strong> Our frontend application is served via Vercel's edge network.
              </li>
            </ul>
          </SubSection>

          <SubSection title="5.2 Security Measures">
            <p>We implement industry-standard security practices including:</p>
            <ul>
              <li>Encryption in transit (TLS 1.2+) for all communications.</li>
              <li>Encryption at rest for all database storage.</li>
              <li>Row-level security (RLS) policies in Supabase so users can only access their own data.</li>
              <li>Short-lived JWT tokens for API authentication.</li>
              <li>OAuth access tokens stored encrypted and never exposed to the frontend.</li>
              <li>Security response headers (X-Content-Type-Options, X-Frame-Options, Referrer-Policy).</li>
              <li>Regular dependency updates and security patch monitoring.</li>
            </ul>
            <p>
              No method of transmission or storage is 100% secure. While we take strong precautions, we cannot
              guarantee absolute security. In the event of a data breach affecting your personal information, we
              will notify you in accordance with applicable law.
            </p>
          </SubSection>
        </Section>

        <Section title="6. Data Retention">
          <ul>
            <li>
              <strong>Voice audio.</strong> Not retained. Processed in memory for transcription and immediately
              discarded.
            </li>
            <li>
              <strong>Short-term conversation context (Redis).</strong> Automatically expires after 24 hours of
              inactivity.
            </li>
            <li>
              <strong>Long-term memory embeddings.</strong> Retained until you delete your account or explicitly
              request deletion.
            </li>
            <li>
              <strong>Uploaded documents.</strong> Retained until you delete them or your account.
            </li>
            <li>
              <strong>Account information.</strong> Retained for the duration of your account plus 30 days after
              deletion to allow recovery and to fulfill any legal obligations.
            </li>
            <li>
              <strong>OAuth tokens.</strong> Retained until you disconnect the integration, revoke access through
              the provider's settings, or delete your account.
            </li>
            <li>
              <strong>Server logs.</strong> Retained for up to 30 days for security and operational monitoring.
            </li>
          </ul>
        </Section>

        <Section title="7. Your Rights and Choices">
          <p>
            Depending on your location, you may have certain rights under applicable privacy laws (including
            GDPR, CCPA, and others):
          </p>
          <ul>
            <li>
              <strong>Access.</strong> You may request a copy of the personal data we hold about you.
            </li>
            <li>
              <strong>Correction.</strong> You may request that we correct inaccurate personal data.
            </li>
            <li>
              <strong>Deletion.</strong> You may request deletion of your account and all associated personal
              data. To request deletion, email us at hamza777usman@gmail.com or use the account deletion feature in
              Settings.
            </li>
            <li>
              <strong>Portability.</strong> You may request an export of your personal data in a
              machine-readable format.
            </li>
            <li>
              <strong>Restriction.</strong> You may request that we restrict processing of your data in certain
              circumstances.
            </li>
            <li>
              <strong>Objection.</strong> You may object to processing of your data where we rely on legitimate
              interests as our legal basis.
            </li>
            <li>
              <strong>Withdraw consent.</strong> Where processing is based on consent (e.g., third-party
              integrations), you may withdraw consent at any time by disconnecting the integration in Settings.
            </li>
            <li>
              <strong>Opt out of sale / sharing (CCPA).</strong> We do not sell personal information. This right
              is automatically satisfied.
            </li>
          </ul>
          <p>
            To exercise any of these rights, contact us at{" "}
            <a href="mailto:hamza777usman@gmail.com">hamza777usman@gmail.com</a>. We will respond within 30 days (or
            sooner as required by law). We may need to verify your identity before fulfilling your request.
          </p>
        </Section>

        <Section title="8. Third-Party Integrations — Your Control">
          <p>
            All third-party integrations (Gmail, Google Calendar, Notion, Slack) are entirely optional. You can:
          </p>
          <ul>
            <li>Connect or disconnect any integration at any time from the Settings page.</li>
            <li>
              Revoke our access directly through the provider's authorization settings (Google Account
              permissions, Notion integrations, Slack app management) at any time.
            </li>
            <li>
              When you disconnect an integration, we immediately delete the stored OAuth tokens for that service
              from our database and cache.
            </li>
          </ul>
          <p>
            Disconnecting an integration does not delete conversation history that may reference data from that
            integration. If you want this data removed, please submit a deletion request as described in
            Section 7.
          </p>
        </Section>

        <Section title="9. Children's Privacy">
          <p>
            Garvis is not directed to children under the age of 13 (or under 16 in the European Economic Area).
            We do not knowingly collect personal information from children. If you are a parent or guardian and
            believe your child has provided us with personal information, please contact us at{" "}
            <a href="mailto:hamza777usman@gmail.com">hamza777usman@gmail.com</a> and we will delete it promptly.
          </p>
        </Section>

        <Section title="10. International Data Transfers">
          <p>
            Garvis is operated from the United States. If you access the Service from outside the United States,
            your information may be transferred to, stored, and processed in the United States or other countries
            where our service providers operate. By using the Service, you consent to such transfers.
          </p>
          <p>
            For users in the European Economic Area (EEA) or United Kingdom, we rely on Standard Contractual
            Clauses (SCCs) or other lawful transfer mechanisms where required for international data transfers.
          </p>
        </Section>

        <Section title="11. Cookies and Tracking Technologies">
          <p>
            Garvis does not use third-party advertising cookies or tracking pixels. We use the following minimal
            technologies:
          </p>
          <ul>
            <li>
              <strong>localStorage.</strong> We store a session UUID in your browser's localStorage to maintain
              conversation continuity. This is not a cookie and cannot be read by third parties.
            </li>
            <li>
              <strong>Supabase auth cookies.</strong> Supabase sets an HttpOnly, secure session cookie when you
              sign in to maintain your authenticated session. This cookie is essential to the Service.
            </li>
          </ul>
          <p>
            We do not use Google Analytics, Facebook Pixel, or other third-party tracking services. We may in
            the future add privacy-respecting analytics (e.g., Plausible or Fathom) and will update this policy
            if we do so.
          </p>
        </Section>

        <Section title="12. California Privacy Rights (CCPA / CPRA)">
          <p>If you are a California resident, you have the following additional rights:</p>
          <ul>
            <li>
              <strong>Right to Know.</strong> You may request information about the categories and specific
              pieces of personal information we have collected, the sources, purposes, and third parties we share
              it with.
            </li>
            <li>
              <strong>Right to Delete.</strong> You may request deletion of your personal information, subject to
              certain exceptions.
            </li>
            <li>
              <strong>Right to Correct.</strong> You may request correction of inaccurate personal information.
            </li>
            <li>
              <strong>Right to Opt-Out of Sale.</strong> We do not sell personal information.
            </li>
            <li>
              <strong>Right to Non-Discrimination.</strong> We will not discriminate against you for exercising
              your privacy rights.
            </li>
          </ul>
          <p>
            To submit a CCPA request, contact us at{" "}
            <a href="mailto:hamza777usman@gmail.com">hamza777usman@gmail.com</a>. We will respond within 45 days.
          </p>
        </Section>

        <Section title="13. European Privacy Rights (GDPR)">
          <p>
            If you are located in the European Economic Area (EEA), United Kingdom, or Switzerland, the
            following applies:
          </p>
          <p>
            <strong>Legal basis for processing.</strong> We process your personal data under the following legal
            bases:
          </p>
          <ul>
            <li>
              <strong>Contract performance</strong> — to provide the Service you have signed up for.
            </li>
            <li>
              <strong>Consent</strong> — for third-party integrations and optional features.
            </li>
            <li>
              <strong>Legitimate interests</strong> — for security monitoring, fraud prevention, and product
              improvement (where your interests do not override ours).
            </li>
            <li>
              <strong>Legal obligation</strong> — to comply with applicable laws and regulations.
            </li>
          </ul>
          <p>
            You have the right to lodge a complaint with your national data protection authority (DPA) if you
            believe we have processed your data unlawfully.
          </p>
        </Section>

        <Section title="14. Changes to This Privacy Policy">
          <p>
            We may update this Privacy Policy from time to time. When we make material changes, we will notify
            you by updating the "Last updated" date at the top of this page and, where required by law, by
            sending you an email notification. We encourage you to review this Privacy Policy periodically.
          </p>
          <p>
            Your continued use of the Service after any changes constitutes your acceptance of the updated
            Privacy Policy.
          </p>
        </Section>

        <Section title="15. Contact Us">
          <p>If you have any questions, concerns, or requests regarding this Privacy Policy or our data practices, please contact us:</p>
          <p>
            <strong>Garvis</strong>
            <br />
            Email:{" "}
            <a href="mailto:hamza777usman@gmail.com">hamza777usman@gmail.com</a>
            <br />
            Website:{" "}
            <a href="https://garvis-v5-4tu4-agent-tigers-projects.vercel.app" target="_blank" rel="noopener noreferrer">
              garvis-v5-4tu4-agent-tigers-projects.vercel.app
            </a>
          </p>
        </Section>

        <div style={{ marginTop: "3rem", paddingTop: "2rem", borderTop: "1px solid var(--border)", display: "flex", gap: "1.5rem" }}>
          <Link href="/" style={{ color: "var(--text3)", fontSize: "0.875rem", textDecoration: "none" }}>
            ← Back to Garvis
          </Link>
          <Link href="/terms" style={{ color: "var(--text3)", fontSize: "0.875rem", textDecoration: "none" }}>
            Terms of Service
          </Link>
        </div>
      </main>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section style={{ marginBottom: "2.5rem" }}>
      <h2
        style={{
          fontFamily: "'Instrument Serif', serif",
          fontSize: "1.375rem",
          fontWeight: 400,
          marginBottom: "1rem",
          paddingBottom: "0.5rem",
          borderBottom: "1px solid var(--border)",
        }}
      >
        {title}
      </h2>
      <div style={{ lineHeight: 1.75, color: "var(--text2)" }}>{children}</div>
    </section>
  );
}

function SubSection({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div style={{ marginBottom: "1.25rem" }}>
      <h3
        style={{
          fontSize: "1rem",
          fontWeight: 600,
          marginBottom: "0.5rem",
          color: "var(--text)",
        }}
      >
        {title}
      </h3>
      {children}
    </div>
  );
}
