<?php

use App\Http\Controllers\Chat\ChatController;
use Illuminate\Support\Facades\Route;
use Inertia\Inertia;

Route::get('/', fn () => Inertia::render('welcome'));

Route::get('/chat', [ChatController::class, 'index'])->name('chat.index');
Route::post('/chat/generate', [ChatController::class, 'generate'])
    ->middleware('throttle:20,1')
    ->name('chat.generate');
Route::get('/chat/{chatMessage}', [ChatController::class, 'show'])
    ->middleware('auth')
    ->name('chat.show');
