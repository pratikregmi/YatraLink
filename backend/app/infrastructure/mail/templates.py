"""Transactional email content (plain text + HTML)."""

from dataclasses import dataclass
from html import escape

from app.models import UserRole


@dataclass(frozen=True)
class EmailContent:
    subject: str
    text: str
    html: str


_ROLE_COPY = {
    UserRole.LOCAL_GUIDE: {
        'subject': 'Confirm your email to activate your YatraLink guide account',
        'headline': 'Confirm your email, guide',
        'intro': (
            'Thanks for signing up to share your local knowledge on YatraLink. '
            'Confirm your email address to activate your local guide account.'
        ),
        'next': (
            'After confirming, log in and complete your guide profile. Profiles are reviewed '
            'before they appear to travelers.'
        ),
        'button': 'Confirm email and continue',
    },
    UserRole.BLOGGER: {
        'subject': 'Confirm your email to start sharing your Nepal stories',
        'headline': 'Confirm your email, storyteller',
        'intro': (
            'Thanks for signing up to share your travel stories on YatraLink. '
            'Confirm your email address to activate your storyteller account.'
        ),
        'next': (
            'After confirming, log in. An admin reviews new storytellers, and once approved '
            'you can publish stories with photos and videos.'
        ),
        'button': 'Confirm my email',
    },
}

_DEFAULT_COPY = {
    'subject': 'Confirm your email to start planning with YatraLink',
    'headline': 'Confirm your email',
    'intro': (
        'Thanks for creating a YatraLink account. Confirm your email address '
        'to start discovering local guides and services across Nepal.'
    ),
    'next': 'After confirming, you can log in with your email and password.',
    'button': 'Confirm my email',
}


def verification_email(*, full_name: str, role: UserRole, link: str, expires_hours: int) -> EmailContent:
    copy = _ROLE_COPY.get(role, _DEFAULT_COPY)
    first_name = full_name.split()[0] if full_name.split() else 'there'
    expiry = f'{expires_hours} hour' + ('' if expires_hours == 1 else 's')

    text = (
        f'Hi {first_name},\n\n'
        f"{copy['intro']}\n\n"
        f'Confirm your email:\n{link}\n\n'
        f'This link expires in {expiry} and can be used once.\n'
        f"{copy['next']}\n\n"
        "If you didn't create a YatraLink account, you can ignore this email.\n\n"
        '- The YatraLink team'
    )

    safe_link = escape(link, quote=True)
    html = f"""<!DOCTYPE html>
<html lang="en">
  <body style="margin:0;padding:0;background:#f3f7fa;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#183d5a;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f7fa;padding:32px 12px;">
      <tr>
        <td align="center">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#ffffff;border-radius:20px;border:1px solid #e4ebf0;overflow:hidden;">
            <tr>
              <td style="background:linear-gradient(135deg,#063c68,#0877c7);padding:28px 32px;">
                <span style="color:#ffffff;font-size:20px;font-weight:800;letter-spacing:-0.02em;">YatraLink</span>
              </td>
            </tr>
            <tr>
              <td style="padding:32px;">
                <h1 style="margin:0 0 12px;font-size:24px;line-height:1.25;color:#063c68;letter-spacing:-0.03em;">{escape(copy['headline'])}</h1>
                <p style="margin:0 0 8px;font-size:15px;line-height:1.6;">Hi {escape(first_name)},</p>
                <p style="margin:0 0 24px;font-size:15px;line-height:1.6;">{escape(copy['intro'])}</p>
                <table role="presentation" cellpadding="0" cellspacing="0">
                  <tr>
                    <td style="border-radius:12px;background:#0877c7;">
                      <a href="{safe_link}" style="display:inline-block;padding:14px 26px;color:#ffffff;font-size:15px;font-weight:700;text-decoration:none;border-radius:12px;">{escape(copy['button'])}</a>
                    </td>
                  </tr>
                </table>
                <p style="margin:24px 0 8px;font-size:13px;line-height:1.6;color:#6c8192;">This link expires in {expiry} and can be used once. {escape(copy['next'])}</p>
                <p style="margin:0 0 4px;font-size:12px;line-height:1.6;color:#6c8192;">Button not working? Paste this link into your browser:</p>
                <p style="margin:0;font-size:12px;line-height:1.6;word-break:break-all;"><a href="{safe_link}" style="color:#0877c7;">{safe_link}</a></p>
              </td>
            </tr>
            <tr>
              <td style="padding:20px 32px;border-top:1px solid #e4ebf0;font-size:12px;line-height:1.6;color:#6c8192;">
                If you didn't create a YatraLink account, you can safely ignore this email.
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""
    return EmailContent(subject=copy['subject'], text=text, html=html)


def notification_email(
    *,
    full_name: str,
    subject: str,
    headline: str,
    paragraphs: list[str],
    button_label: str,
    link: str,
) -> EmailContent:
    """A short transactional notice with one call-to-action link."""
    first_name = full_name.split()[0] if full_name.split() else 'there'
    text = (
        f'Hi {first_name},\n\n'
        + '\n\n'.join(paragraphs)
        + f'\n\n{button_label}:\n{link}\n\n- The YatraLink team'
    )
    safe_link = escape(link, quote=True)
    body = ''.join(
        f'<p style="margin:0 0 14px;font-size:15px;line-height:1.6;">{escape(paragraph)}</p>' for paragraph in paragraphs
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
  <body style="margin:0;padding:0;background:#f3f7fa;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#183d5a;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f7fa;padding:32px 12px;">
      <tr>
        <td align="center">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#ffffff;border-radius:20px;border:1px solid #e4ebf0;overflow:hidden;">
            <tr>
              <td style="background:linear-gradient(135deg,#063c68,#0877c7);padding:28px 32px;">
                <span style="color:#ffffff;font-size:20px;font-weight:800;letter-spacing:-0.02em;">YatraLink</span>
              </td>
            </tr>
            <tr>
              <td style="padding:32px;">
                <h1 style="margin:0 0 12px;font-size:22px;line-height:1.25;color:#063c68;">{escape(headline)}</h1>
                <p style="margin:0 0 14px;font-size:15px;line-height:1.6;">Hi {escape(first_name)},</p>
                {body}
                <table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:10px;">
                  <tr>
                    <td style="border-radius:12px;background:#0877c7;">
                      <a href="{safe_link}" style="display:inline-block;padding:13px 24px;color:#ffffff;font-size:15px;font-weight:700;text-decoration:none;border-radius:12px;">{escape(button_label)}</a>
                    </td>
                  </tr>
                </table>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""
    return EmailContent(subject=subject, text=text, html=html)
