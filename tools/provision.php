<?php
// Copy into <moodle-root>/local/eduqa_provision.php on a dedicated test instance.
define('CLI_SCRIPT', true);
require(__DIR__ . '/../config.php');
require_once($CFG->dirroot . '/user/lib.php');
require_once($CFG->libdir . '/adminlib.php');
require_once($CFG->dirroot . '/webservice/lib.php');

$name = getenv('MOODLE_ADMIN_SERVICE') ?: 'edubridge_qa';
$username = getenv('MOODLE_ADMIN_USERNAME') ?: 'admin';
$user = $DB->get_record('user', ['username' => $username, 'deleted' => 0], '*', MUST_EXIST);
if (!is_siteadmin($user)) {
    throw new RuntimeException('Provisioning account must be a site administrator.');
}
$functions = [
    'core_webservice_get_site_info', 'core_course_create_courses',
    'core_course_get_courses_by_field', 'core_course_get_contents', 'core_course_delete_courses',
    'core_user_create_users', 'core_user_get_users_by_field', 'core_user_delete_users',
    'enrol_manual_enrol_users', 'enrol_manual_unenrol_users', 'core_enrol_get_enrolled_users',
];
\core\session\manager::set_user($user);
$transaction = $DB->start_delegated_transaction();
// Use Moodle's admin setting so REST is also authorized for mobile users.
$mobile = new admin_setting_enablemobileservice('enablemobilewebservice',
    'Enable mobile web services', '', 0);
$error = $mobile->write_setting('1');
if ($error !== '') {
    throw new RuntimeException('Could not enable Moodle mobile services: ' . $error);
}
$service = $DB->get_record('external_services', ['shortname' => $name]);
if (!$service) {
    $service = (object)['name' => 'EduBridge QA', 'shortname' => $name, 'enabled' => 1,
        'restrictedusers' => 1, 'downloadfiles' => 0, 'uploadfiles' => 0, 'timecreated' => time()];
    $service->id = $DB->insert_record('external_services', $service);
}
if (empty($service->restrictedusers) || !empty($service->component)) {
    throw new RuntimeException('Refusing to repurpose an existing unrestricted or plugin-owned service.');
}
$DB->set_field('external_services', 'enabled', 1, ['id' => $service->id]);
foreach ($functions as $function) {
    $DB->get_record('external_functions', ['name' => $function], '*', MUST_EXIST);
    $record = ['externalserviceid' => $service->id, 'functionname' => $function];
    if (!$DB->record_exists('external_services_functions', $record)) {
        $DB->insert_record('external_services_functions', (object)$record);
    }
}
$allowed = ['externalserviceid' => $service->id, 'userid' => $user->id];
if (!$DB->record_exists('external_services_users', $allowed)) {
    $DB->insert_record('external_services_users', (object)($allowed + ['timecreated' => time()]));
}
if (getenv('EDU_LOCAL_BOOTSTRAP') === '1') {
    set_config('enablecompletion', 1);
    set_config('passwordpolicy', 1);
    // Fresh accounts should open the tested screens without onboarding overlays.
    $DB->set_field('tool_usertours_tours', 'enabled', 0);
    foreach (['teacher' => ['Terri', 'Teacher'], 'student' => ['Sam', 'Student']] as $role => $names) {
        $prefix = 'MOODLE_' . strtoupper($role);
        $login = getenv($prefix . '_USERNAME') ?: $role;
        $password = getenv($prefix . '_PASSWORD');
        if (!$password) {
            throw new RuntimeException("Missing password for local {$role} account.");
        }
        if (!$DB->record_exists('user', ['username' => $login, 'deleted' => 0])) {
            user_create_user((object)[
                'username' => $login,
                'password' => $password,
                'firstname' => $names[0],
                'lastname' => $names[1],
                'email' => $role . '@example.invalid',
                'auth' => 'manual',
                'confirmed' => 1,
                'mnethostid' => $CFG->mnet_localhost_id,
            ]);
        }
    }
}
// Site administrators cannot self-create a custom service token via login/token.php.
$context = context_system::instance();
$existing = $DB->record_exists_select('external_tokens',
    'userid = :userid AND externalserviceid = :service AND tokentype = :type' .
    ' AND sid IS NULL AND (validuntil = 0 OR validuntil IS NULL OR validuntil > :now)',
    ['userid' => $user->id, 'service' => $service->id,
     'type' => EXTERNAL_TOKEN_PERMANENT, 'now' => time()]);
if (!$existing) {
    \core_external\util::generate_token(EXTERNAL_TOKEN_PERMANENT, $service,
        $user->id, $context, time() + 30 * DAYSECS, '', 'EduBridge QA CLI');
}
$transaction->allow_commit();
purge_all_caches();
fwrite(STDOUT, "REST services prepared. Python fixtures retrieve the provisioned admin token without printing it.\n");
