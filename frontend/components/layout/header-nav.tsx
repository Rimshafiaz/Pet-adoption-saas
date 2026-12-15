"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";

import { LogOutFailure } from "@/components/account/log-out-failure";
import { Button, ButtonLink } from "@/components/ui/button";
import { Count } from "@/components/ui/count";
import { loginHref } from "@/lib/auth/redirect";
import { useAuthSession, useLogOut } from "@/lib/auth/session";
import { cx } from "@/lib/cx";

import { HEADER_ALERTS_ID } from "./header-bar";

export type NavLink = { href: string; label: string; exact?: boolean; count?: number; countLabel?: string };

const BROWSE_LINKS: NavLink[] = [{ href: "/pets", label: "Browse pets" }];

function isCurrent(pathname: string, href: string, exact = false) {
  return pathname === href || (!exact && pathname.startsWith(`${href}/`));
}

function LinkCount({ link }: { link: NavLink }) {
  if (!link.count) return null;
  return <Count value={link.count} label={link.countLabel ?? `${link.count}`} />;
}

function HeaderLogOutFailure(props: { message: string; pending: boolean; onRetry: () => void; onDismiss: () => void }) {
  const alert = (
    <div className="bg-rose">
      <LogOutFailure {...props} className="page-container py-3" />
    </div>
  );
  const slot = document.getElementById(HEADER_ALERTS_ID);
  return slot ? createPortal(alert, slot) : alert;
}

export function HeaderNav({
  signedIn: serverSignedIn,
  links = BROWSE_LINKS,
  logOutTo = "/",
}: {
  signedIn: boolean | null;
  links?: NavLink[];
  logOutTo?: string;
}) {
  const pathname = usePathname();
  const menu = useRef<HTMLDetailsElement>(null);
  const session = useAuthSession();
  const { logOut: logOutAndGo, phase, error, dismiss } = useLogOut();
  const signedIn = session.status === "unknown" ? serverSignedIn : session.status === "signed-in";
  const pending = phase === "pending" || phase === "signed-out";
  const logOut = () => logOutAndGo(logOutTo);

  useEffect(() => {
    if (menu.current) menu.current.open = false;
  }, [pathname]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const details = menu.current;
      if (event.key !== "Escape" || !details?.open) return;
      details.open = false;
      details.querySelector("summary")?.focus();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  const logInHref = pathname === "/login" || pathname === "/signup" ? "/login" : loginHref(pathname);

  return (
    <>
      <nav aria-label="Main" className="hidden nav:block">
        <ul className="m-0 flex list-none gap-1 p-0">
          {links.map((link) => (
            <li key={link.href}>
              <Link
                href={link.href}
                aria-current={isCurrent(pathname, link.href, link.exact) ? "page" : undefined}
                className="flex items-center gap-2 rounded-full px-3.5 py-2 font-bold no-underline hover:bg-ink/8 aria-[current=page]:bg-ink aria-[current=page]:text-yellow"
              >
                {link.label}
                <LinkCount link={link} />
              </Link>
            </li>
          ))}
        </ul>
      </nav>

      <div className="ml-auto hidden items-center gap-2 nav:flex" aria-busy={signedIn === null || undefined}>
        {signedIn === true && (
          <>
            <ButtonLink
              href="/me"
              variant="dark"
              size="sm"
              aria-current={isCurrent(pathname, "/me") ? "page" : undefined}
            >
              My account
            </ButtonLink>
            <Button variant="quiet" size="sm" onClick={logOut} disabled={pending}>
              {pending ? "Logging out…" : "Log out"}
            </Button>
          </>
        )}
        {signedIn === false && (
          <>
            <ButtonLink
              href={logInHref}
              variant="quiet"
              size="sm"
              aria-current={pathname === "/login" ? "page" : undefined}
            >
              Log in
            </ButtonLink>
            <ButtonLink
              href="/signup"
              variant="dark"
              size="sm"
              aria-current={pathname === "/signup" ? "page" : undefined}
            >
              Sign up
            </ButtonLink>
          </>
        )}
      </div>

      {error && <HeaderLogOutFailure message={error} onRetry={logOut} onDismiss={dismiss} pending={pending} />}

      <details ref={menu} className="group ml-auto nav:hidden">
        <summary
          aria-label="Menu"
          className="flex size-11 cursor-pointer list-none items-center justify-center rounded-full bg-paper shadow-lip [&::-webkit-details-marker]:hidden"
        >
          <svg width="20" height="14" viewBox="0 0 20 14" aria-hidden="true" className="group-open:hidden">
            <path d="M0 1h20M0 7h20M0 13h20" stroke="currentColor" strokeWidth="2.4" />
          </svg>
          <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" className="hidden group-open:block">
            <path d="M2 2l12 12M14 2L2 14" stroke="currentColor" strokeWidth="2.4" />
          </svg>
        </summary>
        <nav
          aria-label="Main"
          className="absolute inset-x-0 top-full z-10 border-t border-ink/15 bg-yellow px-gutter pt-2 pb-6"
        >
          <ul className="m-0 list-none p-0">
            {links.map((link) => (
              <li key={link.href}>
                <MenuLink href={link.href} current={isCurrent(pathname, link.href, link.exact)}>
                  {link.label}
                  <LinkCount link={link} />
                </MenuLink>
              </li>
            ))}
            {signedIn === true && (
              <>
                <li>
                  <MenuLink href="/me" current={isCurrent(pathname, "/me")}>
                    My account
                  </MenuLink>
                </li>
                <li>
                  <button
                    type="button"
                    onClick={() => {
                      if (menu.current) menu.current.open = false;
                      void logOut();
                    }}
                    disabled={pending}
                    className="block w-full cursor-pointer border-b border-ink/15 py-3 text-left font-display text-xl leading-tight font-bold disabled:opacity-50"
                  >
                    {pending ? "Logging out…" : "Log out"}
                  </button>
                </li>
              </>
            )}
            {signedIn === false && (
              <>
                <li>
                  <MenuLink href={logInHref} current={pathname === "/login"}>
                    Log in
                  </MenuLink>
                </li>
                <li>
                  <MenuLink href="/signup" current={pathname === "/signup"}>
                    Sign up
                  </MenuLink>
                </li>
              </>
            )}
          </ul>
        </nav>
      </details>
    </>
  );
}

function MenuLink({ href, current, children }: { href: string; current: boolean; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      aria-current={current ? "page" : undefined}
      className={cx(
        "flex items-center gap-3 border-b border-ink/15 py-3 font-display text-xl leading-tight font-bold no-underline",
        current && "underline decoration-coral decoration-[3px] underline-offset-4",
      )}
    >
      {children}
    </Link>
  );
}
