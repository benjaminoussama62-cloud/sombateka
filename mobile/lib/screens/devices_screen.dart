import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../services/app_services.dart';
import '../theme/premium_theme.dart';
import '../utils/constants.dart';

/// « Appareils connectés » — liste des sessions actives façon Google.
/// Permet de déconnecter un appareil précis ou tous les autres d'un coup
/// (cas du téléphone volé).
class DevicesScreen extends StatefulWidget {
  const DevicesScreen({super.key});

  @override
  State<DevicesScreen> createState() => _DevicesScreenState();
}

class _DevicesScreenState extends State<DevicesScreen> {
  List<Map<String, dynamic>> _sessions = [];
  bool _loading = true;
  String? _error;
  bool _revokingAll = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final sessions = await AppServices.instance.auth.listSessions();
      if (!mounted) return;
      setState(() {
        _sessions = sessions;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString().replaceFirst('Exception: ', '');
        _loading = false;
      });
    }
  }

  DateTime? _parseDate(dynamic raw) {
    final s = raw?.toString() ?? '';
    if (s.isEmpty) return null;
    // Le backend renvoie des dates UTC naïves (sans 'Z') — on force UTC.
    final hasTz = s.endsWith('Z') || RegExp(r'[+-]\d{2}:?\d{2}$').hasMatch(s);
    final dt = DateTime.tryParse(hasTz ? s : '${s}Z');
    return dt?.toLocal();
  }

  String _formatDate(dynamic raw) {
    final dt = _parseDate(raw);
    if (dt == null) return '—';
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final day = DateTime(dt.year, dt.month, dt.day);
    final time = DateFormat('HH:mm').format(dt);
    if (day == today) return "Aujourd'hui à $time";
    if (day == today.subtract(const Duration(days: 1))) return 'Hier à $time';
    return DateFormat('dd MMM yyyy à HH:mm', 'fr').format(dt);
  }

  IconData _deviceIcon(String label) {
    final l = label.toLowerCase();
    if (l.contains('iphone') || l.contains('ios')) return Icons.phone_iphone_rounded;
    if (l.contains('android') || l.contains('samsung') || l.contains('xiaomi') ||
        l.contains('itel') || l.contains('tecno') || l.contains('infinix')) {
      return Icons.phone_android_rounded;
    }
    if (l.contains('windows') || l.contains('mac') || l.contains('linux') ||
        l.contains('desktop') || l.contains('pc')) {
      return Icons.laptop_rounded;
    }
    if (l.contains('tablet') || l.contains('ipad')) return Icons.tablet_rounded;
    return Icons.devices_rounded;
  }

  Future<void> _revokeOne(Map<String, dynamic> session) async {
    final id = session['id'] as int?;
    if (id == null) return;
    final label = session['device_label']?.toString() ?? 'cet appareil';
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Déconnecter cet appareil ?'),
        content: Text(
          '"$label" sera déconnecté de votre compte. La personne devra se '
          'reconnecter avec vos identifiants pour l\'utiliser à nouveau.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Déconnecter', style: TextStyle(color: AppColors.danger)),
          ),
        ],
      ),
    );
    if (confirm != true) return;
    try {
      await AppServices.instance.auth.revokeSession(id);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Appareil déconnecté')),
      );
      _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString().replaceFirst('Exception: ', '')),
          backgroundColor: AppColors.danger,
        ),
      );
    }
  }

  Future<void> _revokeOthers() async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Déconnecter tous les autres appareils ?'),
        content: const Text(
          'Toutes les autres sessions seront fermées — y compris celles que '
          'quelqu\'un d\'autre utiliserait à votre insu. Cet appareil restera '
          'le seul connecté à votre compte.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Annuler'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Tout déconnecter', style: TextStyle(color: AppColors.danger)),
          ),
        ],
      ),
    );
    if (confirm != true) return;
    setState(() => _revokingAll = true);
    try {
      final revoked = await AppServices.instance.auth.revokeOtherSessions();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(revoked == 0
              ? 'Aucune autre session à déconnecter'
              : '$revoked session(s) déconnectée(s)'),
        ),
      );
      _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString().replaceFirst('Exception: ', '')),
          backgroundColor: AppColors.danger,
        ),
      );
    } finally {
      if (mounted) setState(() => _revokingAll = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: PremiumTheme.surface,
      appBar: AppBar(
        title: const Text('Appareils connectés'),
        backgroundColor: Colors.white,
        foregroundColor: PremiumTheme.textDark,
      ),
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: AppColors.primary));
    }
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.wifi_off_rounded, size: 48, color: PremiumTheme.textMuted),
              const SizedBox(height: 12),
              Text(
                _error!,
                textAlign: TextAlign.center,
                style: const TextStyle(color: PremiumTheme.textMuted),
              ),
              const SizedBox(height: 16),
              ElevatedButton.icon(
                onPressed: _load,
                icon: const Icon(Icons.refresh_rounded),
                label: const Text('Réessayer'),
              ),
            ],
          ),
        ),
      );
    }

    final others = _sessions.where((s) => s['is_current'] != true).length;
    return RefreshIndicator(
      color: AppColors.primary,
      onRefresh: _load,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        children: [
          _infoBanner(),
          const SizedBox(height: 16),
          ..._sessions.map(_sessionCard),
          const SizedBox(height: 20),
          if (others > 0)
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                onPressed: _revokingAll ? null : _revokeOthers,
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppColors.danger,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
                icon: _revokingAll
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                      )
                    : const Icon(Icons.logout_rounded),
                label: Text(
                  'Déconnecter les $others autre(s) appareil(s)',
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
              ),
            )
          else
            _secureBanner(),
        ],
      ),
    );
  }

  Widget _infoBanner() {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: PremiumTheme.blue.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(12),
      ),
      child: const Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.shield_rounded, color: PremiumTheme.blue, size: 22),
          SizedBox(width: 10),
          Expanded(
            child: Text(
              'Voici les appareils actuellement connectés à votre compte. '
              'Si vous ne reconnaissez pas un appareil — ou si votre '
              'téléphone a été volé — déconnectez-le ici.',
              style: TextStyle(fontSize: 13, height: 1.4),
            ),
          ),
        ],
      ),
    );
  }

  Widget _secureBanner() {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: PremiumTheme.emerald.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(12),
      ),
      child: const Row(
        children: [
          Icon(Icons.verified_rounded, color: PremiumTheme.emerald, size: 22),
          SizedBox(width: 10),
          Expanded(
            child: Text(
              'Cet appareil est le seul connecté à votre compte.',
              style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }

  Widget _sessionCard(Map<String, dynamic> session) {
    final label = session['device_label']?.toString() ?? 'Appareil inconnu';
    final isCurrent = session['is_current'] == true;
    final lastUsed = _formatDate(session['last_used_at']);
    final created = _formatDate(session['created_at']);

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: isCurrent
            ? Border.all(color: PremiumTheme.emerald.withValues(alpha: 0.4))
            : null,
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: (isCurrent ? PremiumTheme.emerald : PremiumTheme.blue)
                  .withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(
              _deviceIcon(label),
              color: isCurrent ? PremiumTheme.emerald : PremiumTheme.blue,
              size: 24,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        label,
                        style: const TextStyle(
                          fontWeight: FontWeight.w700,
                          fontSize: 15,
                        ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                    if (isCurrent)
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: PremiumTheme.emerald.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(20),
                        ),
                        child: const Text(
                          'Cet appareil',
                          style: TextStyle(
                            color: PremiumTheme.emerald,
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                  ],
                ),
                const SizedBox(height: 6),
                _metaRow(Icons.access_time_rounded, 'Dernière activité : $lastUsed'),
                const SizedBox(height: 3),
                _metaRow(Icons.login_rounded, 'Connecté : $created'),
                if (!isCurrent) ...[
                  const SizedBox(height: 8),
                  GestureDetector(
                    onTap: () => _revokeOne(session),
                    child: const Text(
                      'Déconnecter cet appareil',
                      style: TextStyle(
                        color: AppColors.danger,
                        fontSize: 13,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _metaRow(IconData icon, String text) {
    return Row(
      children: [
        Icon(icon, size: 14, color: PremiumTheme.textMuted),
        const SizedBox(width: 5),
        Expanded(
          child: Text(
            text,
            style: const TextStyle(fontSize: 12, color: PremiumTheme.textMuted),
          ),
        ),
      ],
    );
  }
}
