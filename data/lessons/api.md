# Api
## schema validation
Schema validation checks response structure and data types against a contract.
A user identifier declared as an integer must be numeric.

## idempotent operation
An idempotent operation has the same intended effect when repeated.
Repeating a request to remove the same resource is an example.

## negative API test
A negative API test verifies the response to invalid input or disallowed access.
A request with a revoked token is an example.

## API cleanup
API cleanup removes data created for a test and verifies its absence.
Deleting a temporary course and querying its ID is an example.

