import { LoginForm } from "./LoginForm";
import { safeCallbackUrl } from "@/server/auth/redirect";

export const metadata = { title: "Sign in · TaskTrack" };
export const instant = false;

export default async function LoginPage({ searchParams }: PageProps<"/login">) {
  const sp = await searchParams;
  const raw = Array.isArray(sp.callbackUrl) ? sp.callbackUrl[0] : sp.callbackUrl;
  const callbackUrl = safeCallbackUrl(raw);
  const passwordSet = sp.passwordSet === "1";
  return (
    <section aria-labelledby="signin-heading" className="mx-auto flex min-h-[65vh] max-w-[420px] items-center">
      <div className="it-card w-full space-y-8 p-8 sm:p-10">
        <div className="space-y-5">
          <div aria-hidden="true" className="flex size-12 items-center justify-center rounded-2xl bg-brand-lime text-sm font-bold tracking-tight text-brand-lime-contrast">
            IT
          </div>
          <div className="space-y-2">
            <p className="it-kicker">TaskTrack</p>
            <h1 id="signin-heading" className="it-page-title">Sign in</h1>
            <p className="it-muted text-sm leading-6">Enter your work account details to continue.</p>
          </div>
        </div>
        {passwordSet && (
          <p role="status" className="rounded-xl bg-ok-bg p-3 text-sm leading-6 text-ok">
            Your password is set. Sign in with your new password.
          </p>
        )}
        <LoginForm callbackUrl={callbackUrl} />
      </div>
    </section>
  );
}
