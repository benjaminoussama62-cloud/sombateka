import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:package_info_plus/package_info_plus.dart';
import '../config/app_config.dart';
import '../theme/premium_theme.dart';
import '../utils/constants.dart';
import '../services/data_service.dart';
import '../widgets/user_avatar.dart';
import '../widgets/legal_document_sheet.dart';
import '../widgets/account_setup_banner.dart';
import '../widgets/finalize_account_sheet.dart';
import '../widgets/account_verification_badge.dart';
import 'chat_screen.dart';
import '../utils/friendly_error.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  final DataService _dataService = DataService();
  bool _loading = true;
  Map<String, dynamic>? _kyc;
  List<Map<String, dynamic>> _blockedUsers = [];
  String _appVersion = '';

  Map<String, dynamic>? get _user => _dataService.currentUser;

  bool get _isOfficialSeller =>
      _user != null &&
      (_user!['is_verified_seller'] == true || _user!['status'] == AppStatus.official);

  bool get _accountVerified =>
      _user?['account_verified'] == true || _user?['email_verified'] == true;

  @override
  void initState() {
    super.initState();
    _loadPackageInfo();
    _load();
  }

  Future<void> _loadPackageInfo() async {
    try {
      final info = await PackageInfo.fromPlatform();
      if (mounted) setState(() => _appVersion = '${info.version}+${info.buildNumber}');
    } catch (_) {
      _appVersion = '1.0.0+1';
    }
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      if (await _dataService.hasVerifiedProfile()) {
        await _dataService.refreshUser();
        _kyc = await _dataService.fetchKycStatus();
        _blockedUsers = await _dataService.fetchBlockedUsers();
      }
    } catch (_) {}
    if (mounted) setState(() => _loading = false);
  }

  @override
  void dispose() {
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: PremiumTheme.surface,
      body: Column(
        children: [
          _settingsHeader(context),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator(color: PremiumTheme.blue))
                : SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (_dataService.needsAccountSetup(_user)) ...[
              AccountSetupBanner(
                needsPhone: _dataService.needsPhone(_user),
                needsPassword: _dataService.needsPassword(_user),
                onTap: () async {
                  final ok = await showFinalizeAccountSheet(context);
                  if (ok == true) _load();
                },
              ),
              const SizedBox(height: 16),
            ],
            _buildAccountCard(),
            const SizedBox(height: 20),
            if (_isOfficialSeller) ...[
              _buildSection(
                'Boutique Pro',
                [
                  _buildMenuItem(
                    'Espace Pro',
                    Icons.dashboard_rounded,
                    PremiumTheme.blue,
                    () => Navigator.pushNamed(context, AppRoutes.businessHub),
                  ),
                  _buildMenuItem(
                    'Publier une collection',
                    Icons.grid_view_rounded,
                    PremiumTheme.emerald,
                    () => Navigator.pushNamed(context, AppRoutes.officialCatalogPublish),
                  ),
                  if (AppConfig.paymentsEnabled)
                    _buildMenuItem(
                      'Paiements & Mobile Money',
                      Icons.payments_rounded,
                      PremiumTheme.gold,
                      () => Navigator.pushNamed(context, AppRoutes.paymentSettings),
                    ),
                ],
              ),
              const SizedBox(height: 24),
            ],
            _buildSection(
              'Compte',
              [
                if (_dataService.needsAccountSetup(_user))
                  _buildMenuItem(
                    'Finaliser mon compte',
                    Icons.assignment_turned_in_rounded,
                    AppColors.warning,
                    () async {
                      final ok = await showFinalizeAccountSheet(context);
                      if (ok == true) _load();
                    },
                  ),
                _buildMenuItem(
                  'Modifier profil',
                  Icons.edit_rounded,
                  AppColors.primary,
                  () async {
                    final ok = await Navigator.pushNamed(context, AppRoutes.editProfile);
                    if (ok == true) _load();
                  },
                ),
                if (!_isOfficialSeller && !_accountVerified)
                  _buildMenuItem(
                    'Vérifier mon compte',
                    Icons.mark_email_read_outlined,
                    PremiumTheme.emerald,
                    _showAccountVerificationDialog,
                  ),
                if (!_isOfficialSeller)
                  _buildMenuItem(
                    'Devenir vendeur officiel',
                    Icons.store_rounded,
                    AppColors.gold,
                    () async {
                      await Navigator.pushNamed(context, AppRoutes.officialSeller);
                      _load();
                    },
                  ),
                _buildMenuItem(
                  'Supprimer mon compte',
                  Icons.delete_forever_rounded,
                  AppColors.danger,
                  _deleteAccount,
                ),
              ],
            ),
            
            const SizedBox(height: 24),

            // Sécurité section
            _buildSection(
              "Sécurité",
              [
                _buildMenuItem(
                  "Appareils connectés",
                  Icons.devices_rounded,
                  PremiumTheme.emerald,
                  () => Navigator.pushNamed(context, AppRoutes.devices),
                ),
              ],
            ),

            const SizedBox(height: 24),

            // Notifications section
            _buildSection(
              "Notifications",
              [
                _buildMenuItem(
                  "Paramètres de notification",
                  Icons.notifications_rounded,
                  AppColors.textPrimary,
                  () {
                    _showNotificationSettings();
                  },
                ),
                _buildMenuItem(
                  "Préférences de chat",
                  Icons.chat_rounded,
                  AppColors.textPrimary,
                  () {
                    _showChatPreferences();
                  },
                ),
              ],
            ),
            
            const SizedBox(height: 24),
            
            // Privacy section
            _buildSection(
              "Confidentialité",
              [
                _buildMenuItem(
                  "Paramètres de confidentialité",
                  Icons.lock_rounded,
                  AppColors.textPrimary,
                  () => Navigator.pushNamed(context, AppRoutes.privacy),
                ),
                _buildMenuItem(
                  "Bloquer des utilisateurs",
                  Icons.block_rounded,
                  AppColors.danger,
                  () {
                    _showBlockedUsers();
                  },
                ),
              ],
            ),
            
            const SizedBox(height: 24),
            
            // Payment section (masqué jusqu'à OOO)
            if (!_isOfficialSeller && AppConfig.paymentsEnabled)
              _buildSection(
                "Paiement",
                [
                  _buildMenuItem(
                    "Méthodes de paiement",
                    Icons.payment_rounded,
                    AppColors.textPrimary,
                    () => Navigator.pushNamed(context, AppRoutes.paymentSettings),
                  ),
                  _buildMenuItem(
                    "Historique des transactions",
                    Icons.history_rounded,
                    AppColors.textPrimary,
                    () {
                      _showTransactionHistory();
                    },
                  ),
                ],
              ),
            if (!_isOfficialSeller && AppConfig.paymentsEnabled) const SizedBox(height: 24),
            if (_isOfficialSeller && AppConfig.paymentsEnabled)
              _buildSection(
                'Commandes',
                [
                  _buildMenuItem(
                    'Historique des ventes',
                    Icons.receipt_long_rounded,
                    PremiumTheme.blue,
                    _showTransactionHistory,
                  ),
                ],
              ),
            if (_isOfficialSeller) const SizedBox(height: 24),
            
            // Support section
            _buildSection(
              "Aide & support",
              [
                _buildMenuItem(
                  "Centre d'aide · Assistant",
                  Icons.smart_toy_rounded,
                  PremiumTheme.blue,
                  () {
                    _openTeamChat();
                  },
                ),
                _buildMenuItem(
                  "Signaler un problème",
                  Icons.report_rounded,
                  AppColors.danger,
                  _openTeamChat,
                ),
              ],
            ),
            
            const SizedBox(height: 24),
            
            // Legal section
            _buildSection(
              "Informations légales",
              [
                _buildMenuItem(
                  "Conditions générales",
                  Icons.description_rounded,
                  AppColors.textPrimary,
                  () {
                    _showTermsOfService();
                  },
                ),
                _buildMenuItem(
                  "Politique de confidentialité",
                  Icons.privacy_tip_rounded,
                  AppColors.textPrimary,
                  () {
                    _showPrivacyPolicy();
                  },
                ),
                _buildMenuItem(
                  "Cookies & traceurs",
                  Icons.cookie_rounded,
                  AppColors.textPrimary,
                  () {
                    LegalDocumentSheet.showCookies(context);
                  },
                ),
              ],
            ),
            
            const SizedBox(height: 24),
            
            // Logout button
            Container(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _logout,
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppColors.danger,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(AppConstants.buttonRadius),
                  ),
                ),
                child: const Text(
                  "Déconnexion",
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ),
            ),
            
            const SizedBox(height: 40),
            
            // App version
            Center(
              child: Text(
                "${AppStrings.appName} v${_appVersion.isEmpty ? '1.0.0+1' : _appVersion}",
                style: const TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w500,
                  color: AppColors.textSecondary,
                ),
              ),
            ),
            
            const SizedBox(height: 20),
          ],
        ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildAccountCard() {
    final u = _user;
    final name = _dataService.profileDisplayName(u);
    final phone = u?['phone_e164']?.toString() ?? '—';
    final verified = _isOfficialSeller;
    String kycLabel = 'Compte particulier';
    Color kycColor = PremiumTheme.textMuted;
    if (verified) {
      kycLabel = 'Boutique officielle certifiée';
      kycColor = PremiumTheme.gold;
    } else if (_kyc != null) {
      final st = _kyc!['status']?.toString() ?? '';
      kycLabel = 'Demande KYC : $st';
      kycColor = st == 'pending' ? PremiumTheme.gold : (st == 'rejected' ? AppColors.danger : PremiumTheme.blue);
    }

    return Container(
      padding: const EdgeInsets.all(18),
      decoration: StGlowDecoration(
        borderRadius: PremiumTheme.radiusLg,
        boxShadow: PremiumTheme.softShadow,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              UserAvatar(
                imageUrl: _dataService.profileAvatarUrl,
                name: name,
                radius: 28,
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(name, style: PremiumTheme.display.copyWith(fontSize: 18)),
                    Text(phone, style: PremiumTheme.body.copyWith(color: Colors.white70, fontSize: 13)),
                  ],
                ),
              ),
              if (verified)
                Container(
                  padding: const EdgeInsets.all(6),
                  decoration: BoxDecoration(
                    color: PremiumTheme.gold.withValues(alpha: 0.2),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(Icons.verified_rounded, color: PremiumTheme.gold, size: 20),
                ),
            ],
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.12),
              borderRadius: BorderRadius.circular(20),
            ),
            child: Text(kycLabel, style: TextStyle(color: kycColor, fontWeight: FontWeight.w700, fontSize: 11)),
          ),
          if (!_isOfficialSeller) ...[
            const SizedBox(height: 10),
            AccountVerificationBadge(verified: _accountVerified, lightOnDark: true),
            if (!_accountVerified)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  'Confirmez votre compte par e-mail pour rassurer les acheteurs qui vous contactent.',
                  style: PremiumTheme.body.copyWith(color: Colors.white60, fontSize: 11, height: 1.35),
                ),
              ),
          ],
          const SizedBox(height: 14),
          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: () async {
                    final ok = await Navigator.pushNamed(context, AppRoutes.editProfile);
                    if (ok == true) _load();
                  },
                  style: OutlinedButton.styleFrom(
                    foregroundColor: Colors.white,
                    side: const BorderSide(color: Colors.white38),
                  ),
                  child: const Text('Modifier profil'),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: ElevatedButton(
                  onPressed: () async {
                    if (_isOfficialSeller) {
                      await Navigator.pushNamed(context, AppRoutes.businessHub);
                    } else {
                      await Navigator.pushNamed(context, AppRoutes.officialSeller);
                    }
                    _load();
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: PremiumTheme.gold,
                    foregroundColor: PremiumTheme.navy,
                  ),
                  child: Text(_isOfficialSeller ? 'Espace Pro' : 'Vendeur pro'),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _settingsHeader(BuildContext context) {
    return Container(
      decoration: PremiumTheme.heroGradient,
      child: SafeArea(
        bottom: false,
        minimum: EdgeInsets.zero,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(8, 8, 16, 16),
          child: Row(
            children: [
              IconButton(
                onPressed: () => Navigator.pop(context),
                icon: const Icon(Icons.arrow_back_rounded, color: Colors.white),
              ),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Paramètres', style: PremiumTheme.display.copyWith(fontSize: 22)),
                    Text('Compte, paiements, sécurité', style: PremiumTheme.body.copyWith(color: Colors.white70, fontSize: 12)),
                  ],
                ),
              ),
              const Icon(Icons.tune_rounded, color: PremiumTheme.gold, size: 28),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildSection(String title, List<Widget> items) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.only(left: 4, bottom: 10),
          child: Text(
            title,
            style: PremiumTheme.h1.copyWith(fontSize: 16),
          ),
        ),
        Container(
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: PremiumTheme.radiusMd,
            border: Border.all(color: const Color(0xFFE8ECF4)),
            boxShadow: PremiumTheme.softShadow,
          ),
          child: Column(
            children: items,
          ),
        ),
      ],
    );
  }

  Widget _buildMenuItem(
    String title,
    IconData icon,
    Color color,
    VoidCallback onTap,
  ) {
    return ListTile(
      leading: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: color.withOpacity(0.1),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Icon(icon, color: color, size: 22),
      ),
      title: Text(
        title,
        style: PremiumTheme.label.copyWith(fontSize: 15, color: PremiumTheme.textDark),
      ),
      trailing: const Icon(
        Icons.chevron_right_rounded,
        color: PremiumTheme.textMuted,
        size: 20,
      ),
      onTap: onTap,
    );
  }

  void _showAccountVerificationDialog() {
    final email = _user?['email']?.toString().trim() ?? '';
    if (email.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Ajoutez d\'abord une adresse e-mail dans Modifier profil.')),
      );
      return;
    }
    final codeController = TextEditingController();
    var sending = false;
    var verifying = false;
    var codeSent = false;

    showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          title: const Text('Vérifier mon compte'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'Un code sera envoyé à $email pour confirmer que ce compte vous appartient. Le badge « Compte vérifié » sera visible sur votre profil.',
                style: PremiumTheme.body.copyWith(fontSize: 13),
              ),
              const SizedBox(height: 16),
              OutlinedButton.icon(
                onPressed: sending
                    ? null
                    : () async {
                        setDialogState(() => sending = true);
                        try {
                          final r = await _dataService.sendEmailVerificationCode();
                          if (!ctx.mounted) return;
                          if (r['already_verified'] == true) {
                            Navigator.pop(ctx);
                            await _load();
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(content: Text('Votre compte est déjà vérifié.')),
                            );
                            return;
                          }
                          setDialogState(() => codeSent = true);
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(content: Text('Code envoyé — vérifiez votre boîte e-mail.')),
                          );
                        } catch (e) {
                          if (!ctx.mounted) return;
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(content: Text(friendlyError(e))),
                          );
                        } finally {
                          if (ctx.mounted) setDialogState(() => sending = false);
                        }
                      },
                icon: sending
                    ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.send_rounded, size: 18),
                label: Text(codeSent ? 'Renvoyer le code' : 'Recevoir le code'),
              ),
              if (codeSent) ...[
                const SizedBox(height: 14),
                TextField(
                  controller: codeController,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(
                    labelText: 'Code reçu par e-mail',
                    hintText: '6 chiffres',
                  ),
                ),
              ],
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Fermer')),
            if (codeSent)
              FilledButton(
                onPressed: verifying || codeController.text.trim().length < 4
                    ? null
                    : () async {
                        setDialogState(() => verifying = true);
                        try {
                          await _dataService.verifyMyEmail(codeController.text.trim());
                          if (!ctx.mounted) return;
                          Navigator.pop(ctx);
                          await _load();
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(
                              content: Text('Compte vérifié — badge visible sur votre profil.'),
                              backgroundColor: AppColors.secondary,
                            ),
                          );
                        } catch (e) {
                          if (!ctx.mounted) return;
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(content: Text(friendlyError(e))),
                          );
                        } finally {
                          if (ctx.mounted) setDialogState(() => verifying = false);
                        }
                      },
                child: verifying
                    ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Text('Confirmer'),
              ),
          ],
        ),
      ),
    ).then((_) => codeController.dispose());
  }

  void _deleteAccount() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Supprimer mon compte'),
        content: const Text(
          'Cette action est définitive. Vos annonces actives seront retirées et vos données personnelles anonymisées.\n\n'
          'Les commandes en cours doivent être finalisées avant la suppression.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Annuler'),
          ),
          ElevatedButton(
            onPressed: () async {
              Navigator.pop(context);
              try {
                await _dataService.deleteAccount();
                if (context.mounted) {
                  Navigator.pushReplacementNamed(context, AppRoutes.welcome);
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('Compte supprimé')),
                  );
                }
              } catch (_) {
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text(
                        'Impossible de supprimer le compte. Vérifiez qu\'aucune commande n\'est en cours.',
                      ),
                    ),
                  );
                }
              }
            },
            style: ElevatedButton.styleFrom(
              backgroundColor: AppColors.danger,
              foregroundColor: Colors.white,
            ),
            child: const Text('Supprimer définitivement'),
          ),
        ],
      ),
    );
  }

  void _logout() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text("Déconnexion"),
        content: const Text("Êtes-vous sûr de vouloir vous déconnecter?"),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text("Annuler"),
          ),
          ElevatedButton(
            onPressed: () async {
              Navigator.pop(context);
              await _dataService.clearAllData();
              if (context.mounted) {
                Navigator.pushReplacementNamed(context, AppRoutes.welcome);
              }
            },
            style: ElevatedButton.styleFrom(
              backgroundColor: AppColors.danger,
              foregroundColor: Colors.white,
            ),
            child: const Text("Se déconnecter"),
          ),
        ],
      ),
    );
  }

  void _showNotificationSettings() {
    bool pushNotifications = true;
    bool newMessages = true;
    bool listingUpdates = false;

    showDialog(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setState) => AlertDialog(
          title: const Text("Paramètres de notification"),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              SwitchListTile(
                title: const Text("Notifications push"),
                subtitle: const Text("Recevoir des alertes importantes"),
                value: pushNotifications,
                onChanged: (value) {
                  setState(() {
                    pushNotifications = value;
                  });
                },
              ),
              SwitchListTile(
                title: const Text("Nouveaux messages"),
                subtitle: const Text("Alertes pour les nouveaux messages"),
                value: newMessages,
                onChanged: (value) {
                  setState(() {
                    newMessages = value;
                  });
                },
              ),
              SwitchListTile(
                title: const Text("Mises à jour d'annonces"),
                subtitle: const Text("Changements sur vos annonces"),
                value: listingUpdates,
                onChanged: (value) {
                  setState(() {
                    listingUpdates = value;
                  });
                },
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text("Annuler"),
            ),
            ElevatedButton(
              onPressed: () {
                Navigator.pop(context);
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text("Paramètres sauvegardés"),
                    backgroundColor: AppColors.secondary,
                  ),
                );
              },
              child: const Text("Sauvegarder"),
            ),
          ],
        ),
      ),
    );
  }

  void _showChatPreferences() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text("Préférences de chat"),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              title: const Text("Son des messages"),
              trailing: const Icon(Icons.volume_up_rounded),
              onTap: () {
                Navigator.pop(context);
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text("Son activé"),
                    backgroundColor: AppColors.primary,
                  ),
                );
              },
            ),
            ListTile(
              title: const Text("Vibrations"),
              trailing: const Icon(Icons.vibration_rounded),
              onTap: () {
                Navigator.pop(context);
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text("Vibrations activées"),
                    backgroundColor: AppColors.primary,
                  ),
                );
              },
            ),
            ListTile(
              title: const Text("Messages lus automatiquement"),
              trailing: const Icon(Icons.mark_email_read_rounded),
              onTap: () {
                Navigator.pop(context);
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text("Marquage automatique activé"),
                    backgroundColor: AppColors.primary,
                  ),
                );
              },
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text("Fermer"),
          ),
        ],
      ),
    );
  }

  void _showPrivacySettings() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text("Paramètres de confidentialité"),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              title: const Text("Profil privé"),
              subtitle: const Text("Seuls vos contacts peuvent voir votre profil"),
              trailing: const Icon(Icons.lock_rounded),
              onTap: () {
                Navigator.pop(context);
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text("Profil privé activé"),
                    backgroundColor: AppColors.primary,
                  ),
                );
              },
            ),
            ListTile(
              title: const Text("Masquer statut en ligne"),
              subtitle: const Text("Personne ne voit quand vous êtes en ligne"),
              trailing: const Icon(Icons.visibility_off_rounded),
              onTap: () {
                Navigator.pop(context);
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text("Statut masqué"),
                    backgroundColor: AppColors.primary,
                  ),
                );
              },
            ),
            ListTile(
              title: const Text("Contrôle des données"),
              subtitle: const Text("Gérer vos données personnelles"),
              trailing: const Icon(Icons.storage_rounded),
              onTap: () {
                Navigator.pop(context);
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text("Accès au contrôle des données"),
                    backgroundColor: AppColors.primary,
                  ),
                );
              },
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text("Fermer"),
          ),
        ],
      ),
    );
  }

  void _showBlockedUsers() {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Utilisateurs bloqués'),
        content: SizedBox(
          height: 220,
          width: double.maxFinite,
          child: _blockedUsers.isEmpty
              ? const Center(child: Text('Aucun utilisateur bloqué'))
              : ListView.builder(
                  itemCount: _blockedUsers.length,
                  itemBuilder: (_, index) {
                    final user = _blockedUsers[index];
                    final uid = user['user_id']?.toString() ?? '';
                    return ListTile(
                      title: Text(user['name']?.toString() ?? 'Utilisateur'),
                      trailing: IconButton(
                        icon: const Icon(Icons.lock_open_rounded, color: AppColors.danger),
                        onPressed: () async {
                          if (uid.isEmpty) return;
                          await _dataService.unblockPeer(uid);
                          if (!ctx.mounted) return;
                          setState(() {
                            _blockedUsers.removeAt(index);
                          });
                          Navigator.pop(ctx);
                          if (mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text('Utilisateur débloqué'),
                                backgroundColor: AppColors.secondary,
                              ),
                            );
                          }
                        },
                      ),
                    );
                  },
                ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Fermer')),
        ],
      ),
    );
  }

  void _showPaymentMethods() {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text("Méthodes de paiement"),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: const Color(0xFFFFCB05),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: const Icon(Icons.phone_android, color: Colors.black),
              ),
              title: const Text("MTN Mobile Money"),
              subtitle: const Text("+243 812 345 678"),
              trailing: const Icon(Icons.check_circle, color: AppColors.secondary),
            ),
            ListTile(
              leading: Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: const Color(0xFFFF6600),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: const Icon(Icons.phone_android, color: Colors.white),
              ),
              title: const Text("Orange Money"),
              subtitle: const Text("+243 899 123 456"),
              trailing: const Icon(Icons.add_circle_outline),
            ),
            ListTile(
              leading: Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: const Color(0xFF00C853),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: const Icon(Icons.phone_android, color: Colors.white),
              ),
              title: const Text("Moov Money"),
              subtitle: const Text("Non configuré"),
              trailing: const Icon(Icons.add_circle_outline),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text("Fermer"),
          ),
          ElevatedButton(
            onPressed: () {
              Navigator.pop(context);
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text("Ajouter une méthode de paiement"),
                  backgroundColor: AppColors.primary,
                ),
              );
            },
            child: const Text("Ajouter"),
          ),
        ],
      ),
    );
  }

  Future<void> _showTransactionHistory() async {
    List<Map<String, dynamic>> orders = [];
    try {
      orders = await _dataService.fetchMyOrders();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(friendlyError(e)), backgroundColor: AppColors.danger),
      );
      return;
    }
    if (!mounted) return;
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Mes commandes'),
        content: SizedBox(
          width: double.maxFinite,
          height: 320,
          child: orders.isEmpty
              ? const Center(
                  child: Text('Aucune commande pour le moment', textAlign: TextAlign.center),
                )
              : ListView.separated(
                  itemCount: orders.length,
                  separatorBuilder: (_, __) => const Divider(height: 1),
                  itemBuilder: (_, i) {
                    final o = orders[i];
                    final status = o['status']?.toString() ?? '';
                    final amount = o['amount_cdf'] ?? 0;
                    return ListTile(
                      dense: true,
                      leading: Icon(
                        status == 'paid' ? Icons.check_circle : Icons.receipt_long,
                        color: status == 'paid' ? PremiumTheme.emerald : PremiumTheme.blue,
                      ),
                      title: Text('Commande #${o['id']}'),
                      subtitle: Text('Statut: $status'),
                      trailing: Text('$amount CDF', style: const TextStyle(fontWeight: FontWeight.w700)),
                    );
                  },
                ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Fermer')),
        ],
      ),
    );
  }

  Future<void> _openTeamChat() async {
    try {
      final contact = await _dataService.fetchSupportContact();
      if (!mounted) return;
      final peerId = contact['peer_id']?.toString();
      if (peerId == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Support indisponible'), backgroundColor: AppColors.danger),
        );
        return;
      }
      await Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => ChatScreen(
            peerId: peerId,
            peerName: contact['display_name']?.toString() ?? 'Centre d\'aide SombaTeka',
            isTeamPeer: true,
            allowHelpdeskCompose: true,
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(friendlyError(e)), backgroundColor: AppColors.danger),
      );
    }
  }

  void _showHelpCenter() => _showSupportHub();

  void _showSupportContact() => _showSupportHub();

  void _showSupportHub() {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => Padding(
        padding: EdgeInsets.fromLTRB(16, 0, 16, 16 + MediaQuery.of(ctx).padding.bottom),
        child: Material(
          borderRadius: PremiumTheme.radiusLg,
          clipBehavior: Clip.antiAlias,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(20),
                decoration: PremiumTheme.heroGradient,
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.15),
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(Icons.support_agent_rounded, color: Colors.white, size: 28),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Centre d\'aide SombaTeka', style: PremiumTheme.display.copyWith(fontSize: 18)),
                          Text(
                            'Assistance, modération et comptes pro',
                            style: PremiumTheme.body.copyWith(color: Colors.white70, fontSize: 12),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  children: [
                    _supportHubTile(
                      icon: Icons.smart_toy_rounded,
                      title: 'Assistant SombaTeka',
                      subtitle: 'Bot d\'aide instantané — puis message humain si besoin',
                      onTap: () {
                        Navigator.pop(ctx);
                        _openTeamChat();
                      },
                    ),
                    const SizedBox(height: 10),
                    _supportHubTile(
                      icon: Icons.info_outline_rounded,
                      title: 'Messagerie (onglet Messages)',
                      subtitle: 'Lecture seule : consultez les réponses officielles',
                      onTap: () => Navigator.pop(ctx),
                    ),
                    const SizedBox(height: 10),
                    _supportHubTile(
                      icon: Icons.notifications_rounded,
                      title: 'Notifications',
                      subtitle: 'Alertes KYC, commandes et décisions',
                      onTap: () {
                        Navigator.pop(ctx);
                        Navigator.pushNamed(context, AppRoutes.notifications);
                      },
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _supportHubTile({
    required IconData icon,
    required String title,
    required String subtitle,
    required VoidCallback onTap,
  }) {
    return Material(
      color: const Color(0xFFF8FAFC),
      borderRadius: PremiumTheme.radiusMd,
      child: InkWell(
        onTap: onTap,
        borderRadius: PremiumTheme.radiusMd,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: PremiumTheme.blue.withValues(alpha: 0.1),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Icon(icon, color: PremiumTheme.blue, size: 22),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: PremiumTheme.h1.copyWith(fontSize: 14)),
                    Text(subtitle, style: PremiumTheme.label.copyWith(fontSize: 11)),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right_rounded, color: PremiumTheme.textMuted),
            ],
          ),
        ),
      ),
    );
  }

  void _showReportIssue() => _openTeamChat();

  void _showTermsOfService() {
    LegalDocumentSheet.showTerms(context);
  }

  void _showPrivacyPolicy() {
    LegalDocumentSheet.showPrivacy(context);
  }
}
