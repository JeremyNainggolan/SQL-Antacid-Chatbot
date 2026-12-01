<?php

namespace App\Http\Controllers\Chat;

use App\Exceptions\SqlGenerationException;
use App\Http\Controllers\Controller;
use App\Http\Requests\GenerateSqlRequest;
use App\Models\ChatMessage;
use App\Services\SqlAntacidClient;
use Illuminate\Http\JsonResponse;
use Inertia\Inertia;
use Inertia\Response;

class ChatController extends Controller
{
    /**
     * A new, empty chat. Guests can use it; their queries are not saved.
     */
    public function index(): Response
    {
        return Inertia::render('chat/index', ['active' => null]);
    }

    /**
     * Re-open a saved chat. Only the owner may view it.
     */
    public function show(ChatMessage $chatMessage): Response
    {
        abort_unless($chatMessage->user_id === auth()->id(), 403);

        return Inertia::render('chat/index', [
            'active' => $chatMessage->only(['id', 'question', 'evidence', 'db_schema', 'final_sql']),
        ]);
    }

    /**
     * Generate SQL through the Python service. Signed-in users get the result saved to history.
     */
    public function generate(GenerateSqlRequest $request, SqlAntacidClient $client): JsonResponse
    {
        $data = $request->validated();

        try {
            $sql = $client->generate($data['question'], $data['schema'], $data['evidence'] ?? null);
        } catch (SqlGenerationException $e) {
            return response()->json(['message' => $e->getMessage()], $e->getCode());
        }

        $saved = $request->user()?->chatHistory()->create([
            'question' => $data['question'],
            'evidence' => $data['evidence'] ?? null,
            'db_schema' => $data['schema'],
            'final_sql' => $sql,
        ]);

        return response()->json(['id' => $saved?->id, 'sql' => $sql]);
    }
}
