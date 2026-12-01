<?php

namespace App\Services;

use App\Exceptions\SqlGenerationException;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Client\RequestException;
use Illuminate\Support\Facades\Http;

/**
 * Server-side client for the SQL Antacid Python service (FastAPI).
 *
 * The browser never talks to the Python service directly, so its URL stays private.
 */
class SqlAntacidClient
{
    /**
     * Generate a SQL query for the question against the pasted CREATE TABLE schema.
     *
     * @throws SqlGenerationException
     */
    public function generate(string $question, string $schema, ?string $evidence = null): string
    {
        try {
            $response = Http::baseUrl(config('services.sql_antacid.url'))
                ->timeout(config('services.sql_antacid.timeout'))
                ->acceptJson()
                ->post('/generate-sql', [
                    'question' => $question,
                    'evidence' => $evidence ?? '',
                    'schema' => $schema,
                ])
                ->throw();
        } catch (RequestException $e) {
            // 422 means the service could not parse the schema: that message is safe to show.
            if ($e->response->status() === 422) {
                throw new SqlGenerationException(
                    (string) ($e->response->json('detail') ?: 'The schema could not be parsed.'),
                    422,
                    $e,
                );
            }

            report($e);
            throw new SqlGenerationException('The SQL service failed to generate a query.', 502, $e);
        } catch (ConnectionException $e) {
            report($e);
            throw new SqlGenerationException('The SQL service is unavailable. Please try again later.', 502, $e);
        }

        $sql = $response->json('final_sql');

        if (! is_string($sql) || trim($sql) === '') {
            throw new SqlGenerationException('The SQL service returned an empty result.', 502);
        }

        return $sql;
    }
}
