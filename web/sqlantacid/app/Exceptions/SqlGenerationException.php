<?php

namespace App\Exceptions;

use RuntimeException;

/**
 * Raised when the SQL Antacid service cannot produce a query.
 * The message is safe to show to the user; the code is the HTTP status to return.
 */
class SqlGenerationException extends RuntimeException {}
