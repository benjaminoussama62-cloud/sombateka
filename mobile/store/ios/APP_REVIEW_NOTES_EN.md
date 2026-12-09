# App Review Notes — SombaTeka

## Review video

Full user flow recorded on a physical iPhone:
https://sombatekaonline.com/review/sombateka-review.mp4

The recording shows launch, browsing, search, product details, reporting,
messaging, account settings, and account deletion.

## Demo account

Use the pre-verified demo account entered in the App Store Connect review
information fields. No SMS verification is required for this account.
Phone number fields use the Democratic Republic of the Congo format (+243).

## About the app

SombaTeka is a user-to-user marketplace focused on the Democratic Republic of
the Congo. It connects buyers and sellers across the country and supports
categories such as electronics, fashion, vehicles, and real estate.

## Main features

- Browse and search listings without signing in.
- Create an account or sign in with email and password, Google, or Apple.
- Contact buyers and sellers through in-app messaging.
- Publish listings with photos and manage an account.
- Report listings or users and block users from messaging.
- Delete an account in Settings, or use the account deletion page:
  https://sombatekaonline.com/account-deletion
- Professional seller profiles can be submitted for verification.

## Payments in this build

In-app payments and escrow checkout are disabled in the submitted build.
Buyers and sellers arrange payment and delivery directly with each other.
The app does not collect card details or Mobile Money PINs for an in-app
checkout in this version.

## Services

- Google and Apple sign-in.
- Firebase Cloud Messaging / APNs for push notifications.
- Sentry for crash and error reporting.
- Transactional email for account-related messages.

The app works the same way for reviewers and users. There are no review-only
features or region-specific feature changes.
