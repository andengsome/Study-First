// Place at: frontend/lib/services/ai_service.dart
// Add to pubspec.yaml dependencies:  http: ^1.2.0
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../models/models.dart';

class RecommendedPost {
  final String postId;
  final double score;
  final List<String> reasons;
  RecommendedPost(this.postId, this.score, this.reasons);
}

class AiService {
  // Android emulator -> host PC is 10.0.2.2. Real phone: use your PC's LAN IP.
  // Chrome / desktop: http://127.0.0.1:8000
  static const String baseUrl = 'http://127.0.0.1:8000';

  static Future<List<RecommendedPost>> recommendPosts({
    required UserProfile tutor,
    required List<HelpPost> openPosts,
    required List<TutoringSession> sessions,
    required Map<String, UserProfile> users,
  }) async {
    try {
      final body = {
        // NOTE: never send the password to the AI service
        'tutor': {
          'username': tutor.username,
          'favoriteSubjects': tutor.favoriteSubjects,
          'description': tutor.description,
        },
        'posts': openPosts
            .map((p) => {
                  'id': p.id,
                  'tutee': p.tutee,
                  'subject': p.subject,
                  'course': p.course,
                  'description': p.description,
                  'createdAt': p.createdAt.toUtc().toIso8601String(),
                })
            .toList(),
        'history': sessions
            .where((s) =>
                s.tutor.toLowerCase() == tutor.username.toLowerCase() &&
                s.status == SessionStatus.completed)
            .map((s) => {'subject': s.subject, 'course': s.course})
            .toList(),
        'tutee_ratings': {
          for (final p in openPosts)
            if (users[p.tutee.toLowerCase()]?.averageRating != null)
              p.tutee.toLowerCase():
                  users[p.tutee.toLowerCase()]!.averageRating!,
        },
        'top_k': 50,
      };

      final res = await http
          .post(Uri.parse('$baseUrl/recommend'),
              headers: {'Content-Type': 'application/json'},
              body: jsonEncode(body))
          .timeout(const Duration(seconds: 5));

      if (res.statusCode != 200) return [];
      return (jsonDecode(res.body) as List)
          .map((j) => RecommendedPost(
                j['postId'] as String,
                (j['score'] as num).toDouble(),
                List<String>.from(j['reasons'] ?? []),
              ))
          .toList();
    } catch (e) {
      debugPrint('AiService error: $e'); // fall back to the normal feed
      return [];
    }
  }
}
