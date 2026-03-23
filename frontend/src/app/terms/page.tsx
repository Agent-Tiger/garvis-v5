import Link from "next/link";

export const metadata = {
  title: "Terms of Service — Garvis",
  description: "Garvis Terms of Service: the rules and agreements governing use of Garvis.",
};

export default function TermsPage() {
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
          Terms of Service
        </h1>
        <p style={{ color: "var(--text3)", fontSize: "0.875rem", marginBottom: "2.5rem" }}>
          Effective date: March 22, 2026 &nbsp;|&nbsp; Last updated: March 22, 2026
        </p>

        <Section title="1. Agreement to Terms">
          <p>
            These Terms of Service ("Terms") constitute a legally binding agreement between you ("you" or
            "User") and Garvis ("Garvis," "we," "us," or "our") governing your access to and use of the
            Garvis application and related services (collectively, the "Service").
          </p>
          <p>
            By creating an account, accessing, or using the Service, you affirm that you are at least 13 years
            old (or 16 in the European Economic Area), that you have read and understood these Terms, and that
            you agree to be bound by them. If you are using the Service on behalf of an organization, you
            represent that you have the authority to bind that organization to these Terms.
          </p>
          <p>
            If you do not agree to these Terms, you must not access or use the Service.
          </p>
        </Section>

        <Section title="2. Description of the Service">
          <p>
            Garvis is a voice-first AI companion application that allows users to ask questions, explore ideas,
            learn new things, and interact with connected third-party services (such as Gmail, Google Calendar,
            Notion, and Slack) through natural voice and text conversation powered by artificial intelligence.
          </p>
          <p>
            The Service includes:
          </p>
          <ul>
            <li>Real-time speech-to-text transcription of your voice input.</li>
            <li>AI-generated responses delivered via synthesized voice and text.</li>
            <li>Optional integration with Gmail, Google Calendar, Notion, and Slack.</li>
            <li>Document upload and question-answering over your documents.</li>
            <li>Web search to supplement AI responses with current information.</li>
            <li>Conversation memory to provide context-aware assistance over time.</li>
          </ul>
          <p>
            We reserve the right to modify, suspend, or discontinue the Service (or any part of it) at any time
            with or without notice. We are not liable to you or any third party for any such modification,
            suspension, or discontinuation.
          </p>
        </Section>

        <Section title="3. Eligibility and Accounts">
          <SubSection title="3.1 Eligibility">
            <p>
              You must be at least 13 years of age (or 16 in the EEA) to use the Service. By using the Service,
              you represent that you meet this age requirement. If you are under the applicable age of majority
              in your jurisdiction, you must have parental or guardian consent to use the Service.
            </p>
          </SubSection>

          <SubSection title="3.2 Account Registration">
            <p>
              You may sign up for a Garvis account using Google OAuth or email authentication. You agree to
              provide accurate, current, and complete information during registration and to keep your account
              information up to date.
            </p>
          </SubSection>

          <SubSection title="3.3 Account Security">
            <p>
              You are responsible for maintaining the confidentiality of your account credentials and for all
              activity that occurs under your account. You agree to notify us immediately at{" "}
              <a href="mailto:hamza777usman@gmail.com">hamza777usman@gmail.com</a> if you suspect unauthorized access to
              your account. We are not liable for any loss or damage resulting from unauthorized access to your
              account.
            </p>
          </SubSection>

          <SubSection title="3.4 One Account Per User">
            <p>
              You may maintain only one account. Creating multiple accounts to circumvent usage limits, bans, or
              other restrictions is prohibited.
            </p>
          </SubSection>
        </Section>

        <Section title="4. Acceptable Use">
          <p>
            You agree to use the Service only for lawful purposes and in a manner consistent with these Terms.
            You agree <strong>not</strong> to:
          </p>
          <ul>
            <li>
              Use the Service to generate, transmit, or store content that is illegal, harmful, threatening,
              abusive, harassing, defamatory, obscene, or otherwise objectionable.
            </li>
            <li>
              Use the Service to violate any applicable local, state, national, or international law or
              regulation.
            </li>
            <li>
              Impersonate any person or entity, or falsely state or misrepresent your affiliation with a person
              or entity.
            </li>
            <li>
              Attempt to gain unauthorized access to any portion or feature of the Service, or any other
              systems or networks connected to the Service.
            </li>
            <li>
              Probe, scan, or test the vulnerability of the Service or breach any security or authentication
              measures.
            </li>
            <li>
              Reverse engineer, decompile, disassemble, or otherwise attempt to derive the source code of the
              Service.
            </li>
            <li>
              Use automated means (bots, scrapers, crawlers) to access the Service in a way that sends more
              requests to our servers than a human could reasonably produce in the same period.
            </li>
            <li>
              Use the Service to generate spam, phishing content, malware, or other malicious content.
            </li>
            <li>
              Use the Service to infringe any patent, trademark, trade secret, copyright, or other intellectual
              property right of any party.
            </li>
            <li>
              Use the Service to collect or harvest personal information of other users.
            </li>
            <li>
              Use the Service in any way that could damage, disable, overburden, or impair the Service or its
              infrastructure.
            </li>
            <li>
              Attempt to circumvent usage quotas, rate limits, or feature gates.
            </li>
            <li>
              Share your account credentials with any third party.
            </li>
          </ul>
          <p>
            We reserve the right to investigate and take appropriate action against anyone who violates these
            provisions, including suspending or terminating accounts, reporting to law enforcement, and pursuing
            legal remedies.
          </p>
        </Section>

        <Section title="5. AI-Generated Content — Disclaimer">
          <p>
            The Service uses artificial intelligence to generate responses, summaries, and suggestions.{" "}
            <strong>
              AI-generated content may be inaccurate, incomplete, misleading, or outdated.
            </strong>{" "}
            Garvis is designed to be a helpful companion and learning tool, but it is not a substitute for
            professional advice from qualified experts.
          </p>
          <ul>
            <li>
              <strong>Not professional advice.</strong> Nothing Garvis says constitutes legal, medical,
              financial, psychological, or other professional advice. Always consult a qualified professional
              for decisions with significant consequences.
            </li>
            <li>
              <strong>No guarantee of accuracy.</strong> We do not warrant the accuracy, completeness, or
              reliability of any AI-generated response. You should independently verify important information
              before acting on it.
            </li>
            <li>
              <strong>Your responsibility.</strong> You are solely responsible for how you use the information
              provided by Garvis. Any action you take based on Garvis's responses is at your own risk.
            </li>
          </ul>
        </Section>

        <Section title="6. Third-Party Integrations">
          <p>
            Garvis allows you to optionally connect third-party services (Gmail, Google Calendar, Notion,
            Slack). By connecting a third-party service, you:
          </p>
          <ul>
            <li>
              Authorize Garvis to access that service on your behalf with the permissions you grant.
            </li>
            <li>
              Agree to the terms of service and privacy policies of those third-party services. Garvis is not
              responsible for the practices of third-party services.
            </li>
            <li>
              Acknowledge that your use of those services through Garvis is subject to the respective service's
              terms (Google's Terms of Service, Notion's Terms, Slack's Terms).
            </li>
            <li>
              Understand that Garvis's access to third-party services is limited to the permissions you
              explicitly grant, and you may revoke access at any time.
            </li>
          </ul>
          <p>
            We are not responsible for any actions taken by third-party services, outages of third-party
            services, changes to third-party APIs that affect Garvis's functionality, or data that third-party
            services may collect independently.
          </p>
        </Section>

        <Section title="7. Intellectual Property">
          <SubSection title="7.1 Garvis's Intellectual Property">
            <p>
              The Service, including its software, design, text, graphics, logos, and all other content created
              by Garvis, is owned by or licensed to Garvis and is protected by copyright, trademark, and other
              intellectual property laws. You may not copy, modify, distribute, sell, or lease any part of the
              Service or its content without our written permission.
            </p>
          </SubSection>

          <SubSection title="7.2 Your Content">
            <p>
              You retain ownership of any content you upload or submit to the Service (including documents and
              voice recordings). By submitting content, you grant Garvis a limited, non-exclusive, royalty-free
              license to use, process, and store that content solely to provide the Service to you.
            </p>
            <p>
              You represent and warrant that you own or have the necessary rights to any content you submit, and
              that your content does not infringe the rights of any third party.
            </p>
          </SubSection>

          <SubSection title="7.3 AI Outputs">
            <p>
              AI-generated responses produced by Garvis in response to your queries are provided to you for
              your personal use. We do not claim copyright in AI outputs, but we also do not guarantee that
              AI outputs are free from third-party intellectual property claims.
            </p>
          </SubSection>

          <SubSection title="7.4 Feedback">
            <p>
              If you provide feedback, suggestions, or ideas about the Service, you grant us an irrevocable,
              perpetual, worldwide, royalty-free license to use that feedback for any purpose without
              compensation to you.
            </p>
          </SubSection>
        </Section>

        <Section title="8. Privacy">
          <p>
            Our collection and use of personal information is governed by our{" "}
            <Link href="/privacy">Privacy Policy</Link>, which is incorporated into these Terms by reference.
            By using the Service, you consent to our data practices as described in the Privacy Policy.
          </p>
        </Section>

        <Section title="9. Usage Limits and Quotas">
          <p>
            The Service may impose usage limits (such as daily query quotas) to ensure fair access and system
            stability. These limits are enforced per user account. We reserve the right to modify usage limits
            at any time. Attempting to circumvent usage limits is a violation of these Terms and may result in
            account suspension.
          </p>
          <p>
            We may offer paid plans with higher limits in the future. Details of any paid plans will be
            communicated to you separately and will be governed by additional terms.
          </p>
        </Section>

        <Section title="10. Termination">
          <SubSection title="10.1 Termination by You">
            <p>
              You may terminate your account at any time by using the account deletion feature in the Settings
              page or by contacting us at{" "}
              <a href="mailto:hamza777usman@gmail.com">hamza777usman@gmail.com</a>. Upon deletion, your personal data
              will be handled as described in our Privacy Policy.
            </p>
          </SubSection>

          <SubSection title="10.2 Termination by Garvis">
            <p>
              We may suspend or terminate your access to the Service at any time, with or without cause, and
              with or without notice, including if we believe you have violated these Terms. Upon termination,
              your right to use the Service ceases immediately.
            </p>
          </SubSection>

          <SubSection title="10.3 Effect of Termination">
            <p>
              The following provisions survive termination: Sections 5 (AI Disclaimer), 7 (Intellectual
              Property), 11 (Disclaimer of Warranties), 12 (Limitation of Liability), 13 (Indemnification),
              and 15 (General Provisions).
            </p>
          </SubSection>
        </Section>

        <Section title="11. Disclaimer of Warranties">
          <p>
            THE SERVICE IS PROVIDED "AS IS" AND "AS AVAILABLE" WITHOUT WARRANTIES OF ANY KIND, WHETHER EXPRESS,
            IMPLIED, STATUTORY, OR OTHERWISE. TO THE FULLEST EXTENT PERMITTED BY LAW, GARVIS EXPRESSLY
            DISCLAIMS ALL WARRANTIES, INCLUDING BUT NOT LIMITED TO IMPLIED WARRANTIES OF MERCHANTABILITY,
            FITNESS FOR A PARTICULAR PURPOSE, TITLE, AND NON-INFRINGEMENT.
          </p>
          <p>
            WE DO NOT WARRANT THAT (A) THE SERVICE WILL BE UNINTERRUPTED, ERROR-FREE, OR SECURE; (B) ANY
            DEFECTS WILL BE CORRECTED; (C) THE SERVICE OR ANY SERVER THAT MAKES IT AVAILABLE IS FREE OF
            VIRUSES OR OTHER HARMFUL COMPONENTS; OR (D) AI-GENERATED CONTENT IS ACCURATE, COMPLETE, OR
            RELIABLE.
          </p>
          <p>
            SOME JURISDICTIONS DO NOT ALLOW THE EXCLUSION OF CERTAIN WARRANTIES, SO THE ABOVE EXCLUSIONS MAY
            NOT APPLY TO YOU.
          </p>
        </Section>

        <Section title="12. Limitation of Liability">
          <p>
            TO THE FULLEST EXTENT PERMITTED BY APPLICABLE LAW, IN NO EVENT SHALL GARVIS, ITS OFFICERS,
            DIRECTORS, EMPLOYEES, AGENTS, LICENSORS, OR SERVICE PROVIDERS BE LIABLE FOR ANY INDIRECT,
            INCIDENTAL, SPECIAL, CONSEQUENTIAL, OR PUNITIVE DAMAGES, INCLUDING WITHOUT LIMITATION LOSS OF
            PROFITS, DATA, USE, GOODWILL, OR OTHER INTANGIBLE LOSSES, ARISING OUT OF OR IN CONNECTION WITH:
          </p>
          <ul>
            <li>Your access to or use of (or inability to access or use) the Service.</li>
            <li>Any AI-generated content or response provided by the Service.</li>
            <li>Any conduct or content of third parties on the Service.</li>
            <li>Unauthorized access, use, or alteration of your data.</li>
            <li>Any other matter relating to the Service.</li>
          </ul>
          <p>
            IN NO EVENT WILL GARVIS'S TOTAL LIABILITY TO YOU FOR ALL CLAIMS EXCEED THE GREATER OF (A) THE
            AMOUNT YOU PAID TO GARVIS IN THE TWELVE MONTHS PRECEDING THE CLAIM, OR (B) ONE HUNDRED UNITED
            STATES DOLLARS (USD $100).
          </p>
          <p>
            SOME JURISDICTIONS DO NOT ALLOW THE EXCLUSION OR LIMITATION OF CERTAIN DAMAGES, SO THE ABOVE
            LIMITATIONS MAY NOT APPLY TO YOU.
          </p>
        </Section>

        <Section title="13. Indemnification">
          <p>
            You agree to defend, indemnify, and hold harmless Garvis and its officers, directors, employees,
            agents, licensors, and service providers from and against any claims, liabilities, damages,
            judgments, awards, losses, costs, expenses, or fees (including reasonable attorneys' fees) arising
            out of or relating to your violation of these Terms, your use of the Service, your User content,
            your violation of any third party's rights, or your violation of any applicable law.
          </p>
        </Section>

        <Section title="14. Governing Law and Dispute Resolution">
          <SubSection title="14.1 Governing Law">
            <p>
              These Terms are governed by and construed in accordance with the laws of the United States and
              the State of Delaware, without regard to conflict of law principles.
            </p>
          </SubSection>

          <SubSection title="14.2 Informal Resolution">
            <p>
              Before filing a formal legal claim, you agree to contact us at{" "}
              <a href="mailto:hamza777usman@gmail.com">hamza777usman@gmail.com</a> and attempt to resolve the dispute
              informally. We will try to resolve the issue within 30 days.
            </p>
          </SubSection>

          <SubSection title="14.3 Arbitration">
            <p>
              If informal resolution fails, you agree that any dispute, claim, or controversy arising out of
              or relating to these Terms or the Service shall be resolved by binding individual arbitration
              administered by the American Arbitration Association under its Consumer Arbitration Rules. You
              waive the right to participate in a class action lawsuit or class-wide arbitration.
            </p>
          </SubSection>

          <SubSection title="14.4 Exception">
            <p>
              Either party may seek emergency injunctive relief in a court of competent jurisdiction to
              prevent irreparable harm pending arbitration.
            </p>
          </SubSection>
        </Section>

        <Section title="15. General Provisions">
          <ul>
            <li>
              <strong>Entire Agreement.</strong> These Terms, together with our Privacy Policy, constitute the
              entire agreement between you and Garvis regarding the Service and supersede all prior agreements.
            </li>
            <li>
              <strong>Severability.</strong> If any provision of these Terms is found invalid or unenforceable,
              that provision will be limited or eliminated to the minimum extent necessary, and the remaining
              provisions will remain in full force.
            </li>
            <li>
              <strong>Waiver.</strong> Our failure to enforce any right or provision of these Terms is not a
              waiver of those rights.
            </li>
            <li>
              <strong>Assignment.</strong> You may not assign or transfer your rights under these Terms without
              our written consent. We may assign our rights and obligations without restriction.
            </li>
            <li>
              <strong>No Third-Party Beneficiaries.</strong> These Terms do not confer any rights or remedies
              on any third party.
            </li>
            <li>
              <strong>Force Majeure.</strong> We are not liable for failures or delays caused by circumstances
              beyond our reasonable control, including natural disasters, power outages, internet disruptions,
              or government actions.
            </li>
            <li>
              <strong>Notices.</strong> We may send you notices via email, through the Service interface, or
              by posting on the Service. You may send notices to us at{" "}
              <a href="mailto:hamza777usman@gmail.com">hamza777usman@gmail.com</a>.
            </li>
          </ul>
        </Section>

        <Section title="16. Changes to These Terms">
          <p>
            We reserve the right to modify these Terms at any time. When we make material changes, we will
            notify you by updating the "Last updated" date at the top of this page and, where required by
            applicable law, by notifying you via email or through the Service. Your continued use of the
            Service after any changes constitute your acceptance of the updated Terms.
          </p>
          <p>
            If you do not agree to the modified Terms, you must stop using the Service.
          </p>
        </Section>

        <Section title="17. Contact Us">
          <p>
            If you have any questions about these Terms, please contact us:
          </p>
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
          <Link href="/privacy" style={{ color: "var(--text3)", fontSize: "0.875rem", textDecoration: "none" }}>
            Privacy Policy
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
