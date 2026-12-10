import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../data/app_state.dart';
import '../data/subjects.dart';
import '../models/models.dart';
import 'profile_screen.dart';
import '../services/ai_service.dart';

class BrowsePostsScreen extends StatefulWidget {
  const BrowsePostsScreen({super.key});

  @override
  State<BrowsePostsScreen> createState() => _BrowsePostsScreenState();
}

class _BrowsePostsScreenState extends State<BrowsePostsScreen> {
  String _selectedSubject = 'All subjects';
  final _courseSearchController = TextEditingController();

  // AI recommendations: postId -> recommendation
  Map<String, RecommendedPost> _recs = {};
  bool _loadingRecs = false;

  @override
  void initState() {
    super.initState();
    _courseSearchController.addListener(() {
      setState(() {});
    });
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadRecs());
  }

  Future<void> _loadRecs() async {
    final appState = context.read<AppState>();
    final user = appState.currentUser;
    if (user == null) return;

    final open = appState.posts
        .where((p) =>
            p.status == PostStatus.open &&
            p.tutee.toLowerCase() != user.username.toLowerCase())
        .toList();
    if (open.isEmpty) return;

    setState(() => _loadingRecs = true);
    final recs = await AiService.recommendPosts(
      tutor: user,
      openPosts: open,
      sessions: appState.sessions,
      users: appState.users,
    );
    if (!mounted) return;
    setState(() {
      _recs = {for (final r in recs) r.postId: r};
      _loadingRecs = false;
    });
  }

  @override
  void dispose() {
    _courseSearchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final appState = Provider.of<AppState>(context);
    final currentUser = appState.currentUser;
    final theme = Theme.of(context);

    if (currentUser == null) {
      return const Scaffold(
        body: Center(child: Text('Not logged in.')),
      );
    }

    final pendingOffers = appState.pendingOffersBy(currentUser.username);

    // Filter open posts from other users
    final query = _courseSearchController.text.trim().toLowerCase();
    final openPosts = appState.posts.where((p) {
      if (p.status != PostStatus.open) return false;
      // Exclude own posts
      if (p.tutee.toLowerCase() == currentUser.username.toLowerCase())
        return false;
      // Filter by subject
      if (_selectedSubject != 'All subjects') {
        if (p.subject != _selectedSubject) return false;
      }
      // Filter by course code only (not description)
      if (query.isNotEmpty) {
        if (!p.course.toLowerCase().contains(query)) {
          return false;
        }
      }
      return true;
    }).toList();

    // AI ranking: highest score first (falls back to normal order if no recs)
    if (_recs.isNotEmpty) {
      openPosts.sort((a, b) =>
          (_recs[b.id]?.score ?? -1).compareTo(_recs[a.id]?.score ?? -1));
    }

    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Become a Tutor'),
          bottom: TabBar(
            tabs: [
              const Tab(text: 'Browse Posts'),
              Tab(text: 'My Pending Requests (${pendingOffers.length}/3)'),
            ],
          ),
        ),
        body: TabBarView(
          children: [
            // Tab 1: Browse Posts
            RefreshIndicator(
              onRefresh: () async {
                await appState.syncFromFirestore();
                await _loadRecs();
              },
              child: Column(
                children: [
                  if (_loadingRecs) const LinearProgressIndicator(),
                  // Filters Bar
                  Container(
                    padding: const EdgeInsets.all(16.0),
                    color: theme.colorScheme.surfaceContainerHighest
                        .withOpacity(0.3),
                    child: Column(
                      children: [
                        Row(
                          children: [
                            // Campus (BSU read-only)
                            Expanded(
                              flex: 1,
                              child: TextFormField(
                                initialValue: 'BSU',
                                enabled: false,
                                decoration: const InputDecoration(
                                  labelText: 'Campus',
                                  border: OutlineInputBorder(),
                                  isDense: true,
                                ),
                              ),
                            ),
                            const SizedBox(width: 12),
                            // Subject Filter Dropdown
                            Expanded(
                              flex: 2,
                              child: DropdownButtonFormField<String>(
                                value: _selectedSubject,
                                decoration: const InputDecoration(
                                  labelText: 'Subject',
                                  border: OutlineInputBorder(),
                                  isDense: true,
                                ),
                                items: [
                                  const DropdownMenuItem(
                                    value: 'All subjects',
                                    child: Text('All subjects'),
                                  ),
                                  ...kPresetSubjects.keys.map((sub) {
                                    return DropdownMenuItem(
                                      value: sub,
                                      child: Text(sub),
                                    );
                                  }),
                                ],
                                onChanged: (val) {
                                  setState(() {
                                    _selectedSubject = val ?? 'All subjects';
                                  });
                                },
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        // Course Search (matches course code only)
                        TextField(
                          controller: _courseSearchController,
                          decoration: const InputDecoration(
                            labelText: 'Search course code (e.g. MATH 101)',
                            border: OutlineInputBorder(),
                            prefixIcon: Icon(Icons.search),
                            isDense: true,
                          ),
                        ),
                      ],
                    ),
                  ),
                  // Posts List
                  Expanded(
                    child: openPosts.isEmpty
                        ? const SingleChildScrollView(
                            physics: AlwaysScrollableScrollPhysics(),
                            child: SizedBox(
                              height: 300,
                              child: Center(
                                child: Text(
                                  'No posts match your filters.',
                                  style: TextStyle(
                                      fontSize: 16, color: Colors.grey),
                                ),
                              ),
                            ),
                          )
                        : ListView.builder(
                            physics: const AlwaysScrollableScrollPhysics(),
                            padding: const EdgeInsets.all(16.0),
                            itemCount: openPosts.length,
                            itemBuilder: (context, index) {
                              final post = openPosts[index];
                              final alreadyRequested = appState.hasPendingOffer(
                                  currentUser.username, post.id);

                              return Card(
                                margin: const EdgeInsets.only(bottom: 16),
                                elevation: 2,
                                child: Padding(
                                  padding: const EdgeInsets.all(16.0),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Row(
                                        children: [
                                          Chip(
                                            label: Text(post.subject),
                                            backgroundColor: theme
                                                .colorScheme.primaryContainer,
                                          ),
                                          const SizedBox(width: 8),
                                          Text(
                                            post.course,
                                            style: const TextStyle(
                                              fontWeight: FontWeight.bold,
                                              fontSize: 16,
                                            ),
                                          ),
                                          const Spacer(),
                                          InkWell(
                                            onTap: () {
                                              Navigator.push(
                                                context,
                                                MaterialPageRoute(
                                                  builder: (_) => ProfileScreen(
                                                      username: post.tutee),
                                                ),
                                              );
                                            },
                                            child: Text(
                                              'by @${post.tutee}',
                                              style: TextStyle(
                                                color:
                                                    theme.colorScheme.primary,
                                                fontWeight: FontWeight.bold,
                                              ),
                                            ),
                                          ),
                                        ],
                                      ),
                                      const SizedBox(height: 12),
                                      Text(post.description),
                                      if (_recs[post.id] != null &&
                                          _recs[post.id]!
                                              .reasons
                                              .isNotEmpty) ...[
                                        const SizedBox(height: 10),
                                        Row(
                                          crossAxisAlignment:
                                              CrossAxisAlignment.start,
                                          children: [
                                            Icon(Icons.auto_awesome,
                                                size: 16,
                                                color:
                                                    theme.colorScheme.tertiary),
                                            const SizedBox(width: 6),
                                            Expanded(
                                              child: Text(
                                                '${(_recs[post.id]!.score > 0.3) ? "Recommended: " : ""}'
                                                '${_recs[post.id]!.reasons.join(" • ")}',
                                                style: theme.textTheme.bodySmall
                                                    ?.copyWith(
                                                  color: theme
                                                      .colorScheme.tertiary,
                                                  fontWeight: FontWeight.w600,
                                                ),
                                              ),
                                            ),
                                          ],
                                        ),
                                      ],
                                      const SizedBox(height: 16),
                                      Row(
                                        children: [
                                          Expanded(
                                            child: Text(
                                              'Campus: ${post.campus} • Posted: ${post.createdAt.month}/${post.createdAt.day}',
                                              style: theme.textTheme.bodySmall,
                                              overflow: TextOverflow.ellipsis,
                                            ),
                                          ),
                                          const SizedBox(width: 8),
                                          alreadyRequested
                                              ? const OutlinedButton(
                                                  onPressed: null,
                                                  child: Text('Requested'),
                                                )
                                              : FilledButton.icon(
                                                  onPressed: () {
                                                    final error = appState
                                                        .sendOffer(post.id);
                                                    if (error != null) {
                                                      ScaffoldMessenger.of(
                                                              context)
                                                          .showSnackBar(
                                                        SnackBar(
                                                            content:
                                                                Text(error)),
                                                      );
                                                    } else {
                                                      ScaffoldMessenger.of(
                                                              context)
                                                          .showSnackBar(
                                                        const SnackBar(
                                                            content: Text(
                                                                'Request sent')),
                                                      );
                                                    }
                                                  },
                                                  icon: const Icon(
                                                      Icons.handshake,
                                                      size: 16),
                                                  label: const Text(
                                                      'Offer to tutor'),
                                                  style: FilledButton.styleFrom(
                                                    padding: const EdgeInsets
                                                        .symmetric(
                                                        horizontal: 10,
                                                        vertical: 8),
                                                  ),
                                                ),
                                        ],
                                      ),
                                    ],
                                  ),
                                ),
                              );
                            },
                          ),
                  ),
                ],
              ),
            ),
            // Tab 2: My Pending Requests
            RefreshIndicator(
              onRefresh: () async {
                await appState.syncFromFirestore();
              },
              child: pendingOffers.isEmpty
                  ? const SingleChildScrollView(
                      physics: AlwaysScrollableScrollPhysics(),
                      child: SizedBox(
                        height: 300,
                        child: Center(
                          child: Text(
                            'No pending requests.',
                            style: TextStyle(fontSize: 16, color: Colors.grey),
                          ),
                        ),
                      ),
                    )
                  : ListView.builder(
                      physics: const AlwaysScrollableScrollPhysics(),
                      padding: const EdgeInsets.all(16.0),
                      itemCount: pendingOffers.length,
                      itemBuilder: (context, index) {
                        final offer = pendingOffers[index];
                        final post =
                            appState.posts.cast<HelpPost?>().firstWhere(
                                  (p) => p?.id == offer.postId,
                                  orElse: () => null,
                                );

                        return Card(
                          margin: const EdgeInsets.only(bottom: 12),
                          child: Padding(
                            padding: const EdgeInsets.all(16.0),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Chip(
                                      label: Text(post?.subject ?? 'Subject'),
                                      backgroundColor:
                                          theme.colorScheme.secondaryContainer,
                                    ),
                                    const SizedBox(width: 8),
                                    Text(
                                      post?.course ?? '',
                                      style: const TextStyle(
                                        fontWeight: FontWeight.bold,
                                      ),
                                    ),
                                    const Spacer(),
                                    InkWell(
                                      onTap: () {
                                        Navigator.push(
                                          context,
                                          MaterialPageRoute(
                                            builder: (_) => ProfileScreen(
                                                username: offer.tutee),
                                          ),
                                        );
                                      },
                                      child: Text(
                                        'for @${offer.tutee}',
                                        style: TextStyle(
                                          color: theme.colorScheme.primary,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                                if (post != null) ...[
                                  const SizedBox(height: 8),
                                  Text(post.description),
                                ],
                                const SizedBox(height: 12),
                                Align(
                                  alignment: Alignment.centerRight,
                                  child: OutlinedButton.icon(
                                    onPressed: () {
                                      appState.withdrawOffer(offer.id);
                                      ScaffoldMessenger.of(context)
                                          .showSnackBar(
                                        const SnackBar(
                                            content: Text('Offer withdrawn')),
                                      );
                                    },
                                    icon: const Icon(Icons.undo, size: 18),
                                    label: const Text('Withdraw'),
                                    style: OutlinedButton.styleFrom(
                                      foregroundColor: theme.colorScheme.error,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
            ),
          ],
        ),
      ),
    );
  }
}
