# MCP Integration Test Prompts for trRosettaRNA_v1_1

## Tool Discovery Tests

### Prompt 1: List All Tools
"What MCP tools are available from trRosettaRNA_v1_1? Give me a brief description of each."

**Expected**: List of 13 tools including sync and async tools

### Prompt 2: Tool Details
"Explain how to use the verify_rna_setup tool, including all parameters."

**Expected**: Detailed explanation with parameters and usage examples

## Sync Tool Tests

### Prompt 3: Basic Setup Verification
"Use verify_rna_setup with test_model_loading=false and verbose=true"

**Expected**: Verification results within 30 seconds

### Prompt 4: Geometry Prediction Test
"Use predict_rna_geometry with input_file='examples/data/seq.a3m'"

**Expected**: Geometry predictions with output file path

### Prompt 5: MSA-based Prediction Test
"Use predict_rna_with_msa with input_file='examples/data/seq.a3m' and ss_file='examples/data/seq_fixed.dbn'"

**Expected**: Structure predictions with MSA constraints

### Prompt 6: File Validation Test
"Use validate_rna_input_files to check 'examples/data/seq.a3m' and 'examples/data/seq_fixed.dbn'"

**Expected**: Validation results for both files

### Prompt 7: Example Data Info
"Use get_example_data_info to see what test files are available"

**Expected**: List of example files with descriptions and usage examples

### Prompt 8: Error Handling Test
"Try using predict_rna_geometry with a non-existent file '/fake/path.a3m'"

**Expected**: Clear error message about file not found

## Submit API Tests (Long-running tasks)

### Prompt 9: Submit Geometry Job
"Use submit_rna_geometry_prediction with input_file='examples/data/seq.a3m' and job_name='test_geometry'"

**Expected**: Job submitted with job_id returned

### Prompt 10: Check Job Status
"Use get_job_status with the job_id from the previous submission"

**Expected**: Job status (pending/running/completed) with timestamps

### Prompt 11: Submit MSA Job
"Use submit_rna_msa_prediction with input_file='examples/data/seq.a3m', ss_file='examples/data/seq_fixed.dbn', and job_name='test_msa'"

**Expected**: Job submitted with job_id

### Prompt 12: List All Jobs
"Use list_jobs to see all submitted jobs"

**Expected**: List of all jobs with statuses

### Prompt 13: Get Job Results
"Use get_job_result with a completed job_id"

**Expected**: Results or error if not completed

### Prompt 14: View Job Logs
"Use get_job_log with job_id and tail=20"

**Expected**: Last 20 lines of job execution logs

### Prompt 15: Cancel Job (if applicable)
"Use cancel_job with a running job_id"

**Expected**: Job cancelled message

## Batch Processing Tests

### Prompt 16: Submit Batch Geometry
"Use submit_batch_rna_prediction with input_files=['examples/data/seq.a3m'], prediction_type='geometry', and output_dir='results/batch/'"

**Expected**: Batch job submitted

### Prompt 17: Submit Batch MSA
"Use submit_batch_rna_prediction with input_files=['examples/data/seq.a3m'], prediction_type='msa', ss_files=['examples/data/seq_fixed.dbn']"

**Expected**: Batch MSA job submitted

### Prompt 18: Check Batch Status
"Check the status of the batch job from prompt 16"

**Expected**: Batch job status information

## Error Handling Tests

### Prompt 19: Invalid File Format
"Try using predict_rna_geometry with input_file='examples/data/seq.fasta'"

**Expected**: Error about expected .a3m format

### Prompt 20: Missing Required Parameter
"Try using predict_rna_with_msa with only input_file='examples/data/seq.a3m'"

**Expected**: Error about missing ss_file parameter

### Prompt 21: Invalid Batch Parameters
"Try using submit_batch_rna_prediction with prediction_type='invalid_type'"

**Expected**: Error about invalid prediction type

### Prompt 22: Non-existent Job ID
"Use get_job_status with job_id='fake123'"

**Expected**: Error about job not found

## End-to-End Scenarios

### Prompt 23: Complete Workflow
"I want to analyze the RNA sequence in examples/data/seq.a3m. First, verify the setup, then validate the input file, and finally run a geometry prediction."

**Expected**: Step-by-step execution with setup verification, file validation, and geometry prediction

### Prompt 24: MSA Analysis Pipeline
"Analyze examples/data/seq.a3m with secondary structure constraints from examples/data/seq_fixed.dbn. Use both sync and async methods and compare the approaches."

**Expected**: Both immediate and background processing with comparison

### Prompt 25: Batch Processing Workflow
"I need to process the sequence file examples/data/seq.a3m using both geometry and MSA prediction methods. Submit them as separate batch jobs and monitor their progress."

**Expected**: Two batch jobs submitted with monitoring

### Prompt 26: Error Recovery Scenario
"Submit a geometry prediction job for a large file. If it takes too long, show me how to check the logs and potentially cancel it."

**Expected**: Job submission, status checking, log viewing, and cancellation workflow

### Prompt 27: Job Triage
"Show me all currently running and failed jobs, and advise how to clean up failed ones."

**Expected**: `list_jobs` output (`jobs`/`status`/`total`) plus advisory cleanup
guidance. NOTE: per-job resource usage and an automated cleanup tool are not
provided by this server.

## Performance Tests

### Prompt 28: Concurrent Operations
"Submit multiple geometry prediction jobs simultaneously and track their execution."

**Expected**: Multiple jobs running concurrently

### Prompt 29: Largest Available Example
"Run a prediction on the largest available example file (examples/data/seq.a3m, 49 nt)."

**Expected**: Prediction completes; NOTE: the repo ships no large-sequence fixture,
so large-input behaviour is out of scope.

### Prompt 30: Stress Testing
"Submit 5 concurrent batch jobs and monitor system stability."

**Expected**: System remains stable under load

## Integration Tests

### Prompt 31: Cross-tool Validation
"Use validate_rna_input_files first, then use the validated files with predict_rna_with_msa."

**Expected**: Seamless integration between validation and prediction tools

### Prompt 32: Output Processing
"After completing a prediction job, show me how to access and interpret the output files."

**Expected**: File access instructions and interpretation guidance

### Prompt 33: Configuration Testing
"Test the setup verification with different verbosity levels and model loading options."

**Expected**: Different output detail levels based on configuration

## Real-World Usage Scenarios

### Prompt 34: Research Workflow
"I'm studying RNA structure prediction. Walk me through the complete workflow from sequence input to final structure analysis."

**Expected**: Complete research pipeline demonstration

### Prompt 35: Production Usage
"I need to process 10 RNA sequences efficiently. What's the best approach using these tools?"

**Expected**: Optimal batch processing strategy

### Prompt 36: Troubleshooting Guide
"My job failed with an error. Show me how to diagnose and fix the issue."

**Expected**: Debugging workflow with log analysis

---

## Actual Response Shapes

Tools do **not** share one envelope; each returns its own JSON-serialisable dict:

- `predict_rna_geometry` / `predict_rna_with_msa`:
  `{"status":"success","output_file":...,"metadata":{...},"predictions":{"contact":[[...]]},"distance_keys":[...],"note":...}`
  (full distance distributions live in `output_file` `.npz`)
- `verify_rna_setup`: `{"status":"success|error","results":{...},"summary":{"passed":n,"total":m,"success":bool},"metadata":{...}}`
- `validate_rna_input_files`: `{"status":"success","validation":{"input_file":{...},"ss_file":{...}}}`
- `get_example_data_info`: `{"status":"success","examples_dir":...,"available_files":{...},"usage_examples":{...}}`
- `list_jobs`: `{"status":"success","jobs":[...],"total":n}`
- `get_job_status` / `get_job_result` / `get_job_log`: `{"status":...,...}`
- submit tools: `{"status":"submitted","job_id":...,"message":...}`

Failure paths use `{"status":"error","error":"..."}` (missing required arguments are
rejected by the MCP framework before the tool runs).

## Success Criteria

- ✅ All sync tools respond within 2 minutes
- ✅ All submit tools return job_id immediately
- ✅ Job management tools work correctly
- ✅ Error messages are clear and helpful
- ✅ File validation catches error cases (`validate_rna_input_files` and the `predict_*` tools both enforce the `.a3m`/`.dbn|.ct|.prob` contract)
- ✅ Batch processing handles multiple inputs
- ✅ End-to-end workflows complete successfully
- ✅ System remains stable under load

## Notes for Testers

1. Run prompts in order for logical progression
2. Save job_ids from submit operations for later status checks
3. Verify output files are created and accessible
4. Test both happy path and error scenarios
5. Monitor system resources during batch operations
6. Document any unexpected behaviors or errors