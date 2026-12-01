<?php

use App\Models\ChatMessage;
use App\Models\User;
use Illuminate\Support\Facades\Http;

const SCHEMA = 'CREATE TABLE stores (id INTEGER PRIMARY KEY, name TEXT);';

function payload(array $overrides = []): array
{
    return array_merge([
        'question' => 'How many stores are there?',
        'schema' => SCHEMA,
        'evidence' => '',
    ], $overrides);
}

function fakeService(): void
{
    Http::fake([
        '*/generate-sql' => Http::response(['final_sql' => 'SELECT COUNT(*) FROM stores;']),
    ]);
}

test('guests can open the chat page', function () {
    $this->get('/chat')->assertOk();
});

test('guests generate SQL without anything being saved', function () {
    fakeService();

    $this->postJson('/chat/generate', payload())
        ->assertOk()
        ->assertJson(['id' => null, 'sql' => 'SELECT COUNT(*) FROM stores;']);

    expect(ChatMessage::count())->toBe(0);
});

test('the Python service receives the question, evidence and schema', function () {
    fakeService();

    $this->postJson('/chat/generate', payload(['evidence' => 'a store is a row']));

    Http::assertSent(fn ($request) => str_ends_with($request->url(), '/generate-sql')
        && $request['question'] === 'How many stores are there?'
        && $request['evidence'] === 'a store is a row'
        && $request['schema'] === SCHEMA);
});

test('signed-in users get their chat saved', function () {
    fakeService();
    $user = User::factory()->create();

    $this->actingAs($user)->postJson('/chat/generate', payload())->assertOk();

    $saved = $user->chatHistory()->first();
    expect($saved->question)->toBe('How many stores are there?')
        ->and($saved->final_sql)->toBe('SELECT COUNT(*) FROM stores;');
});

test('question and schema are required', function () {
    $this->postJson('/chat/generate', ['evidence' => ''])
        ->assertUnprocessable()
        ->assertJsonValidationErrors(['question', 'schema']);
});

test('a schema rejected by the service is reported as 422 with its message', function () {
    Http::fake(['*/generate-sql' => Http::response(['detail' => 'No CREATE TABLE statement found.'], 422)]);

    $this->postJson('/chat/generate', payload())
        ->assertUnprocessable()
        ->assertJson(['message' => 'No CREATE TABLE statement found.']);
});

test('a failing service is reported as 502 without leaking details', function () {
    Http::fake(['*/generate-sql' => Http::response(['detail' => 'secret internal error'], 500)]);

    $this->postJson('/chat/generate', payload())
        ->assertStatus(502)
        ->assertJson(['message' => 'The SQL service failed to generate a query.']);
});

test('only the owner can reopen a saved chat', function () {
    $owner = User::factory()->create();
    $chat = $owner->chatHistory()->create([
        'question' => 'q', 'db_schema' => SCHEMA, 'final_sql' => 'SELECT 1',
    ]);

    $this->get("/chat/{$chat->id}")->assertRedirect('/login');
    $this->actingAs(User::factory()->create())->get("/chat/{$chat->id}")->assertForbidden();
    $this->actingAs($owner)->get("/chat/{$chat->id}")->assertOk();
});

test('recent chats are shared with the sidebar for signed-in users', function () {
    $user = User::factory()->create();
    $user->chatHistory()->create(['question' => 'first', 'db_schema' => SCHEMA, 'final_sql' => 'SELECT 1']);

    $this->actingAs($user)->get('/chat')->assertInertia(
        fn ($page) => $page->has('history', 1)->where('history.0.question', 'first')
    );
});
