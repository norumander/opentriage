<?php

/**
 * OpenTriage bridge page — resolves patient PID to FHIR UUID and renders
 * the triage frontend in an iframe.
 *
 * @package   OpenEMR
 * @link      https://www.open-emr.org
 * @author    OpenTriage Contributors
 * @copyright Copyright (c) 2026 OpenTriage Contributors
 * @license   https://github.com/openemr/openemr/blob/master/LICENSE GNU General Public License 3
 */

// Bootstrap OpenEMR (5 levels up from public/triage.php to interface/)
require_once dirname(__FILE__, 5) . '/globals.php';

use OpenEMR\Common\Acl\AclMain;
use OpenEMR\Common\Uuid\UuidRegistry;
use OpenEMR\Services\PatientService;

// Require at least patient demographics read access
if (!AclMain::aclCheckCore('patients', 'demo')) {
    echo '<p>Access denied.</p>';
    exit;
}

$pid = $_GET['pid'] ?? $_SESSION['pid'] ?? '';
if (empty($pid)) {
    echo '<p>No patient selected. Please open a patient chart first.</p>';
    exit;
}

// Resolve the internal PID (integer) to a FHIR UUID (string)
$patientService = new PatientService();
$uuidBinary = $patientService->getUuid($pid);
if ($uuidBinary === false) {
    echo '<p>Could not resolve patient UUID for PID: ' . text($pid) . '</p>';
    exit;
}
$patientUuid = UuidRegistry::uuidToString($uuidBinary);

// The Next.js frontend runs on the host at port 3000.
// The browser (not Docker) resolves this URL, so localhost is correct.
$frontendBase = 'http://localhost:3000';
$iframeSrc = $frontendBase . '/?patientId=' . urlencode($patientUuid) . '&embedded=true';
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>OpenTriage</title>
    <style>
        html, body { margin: 0; padding: 0; overflow: hidden; height: 100%; }
        iframe { width: 100%; height: 100%; border: none; }
    </style>
</head>
<body>
    <iframe
        src="<?php echo attr($iframeSrc); ?>"
        allow="clipboard-write"
        title="OpenTriage Clinical Decision Support"
    ></iframe>
</body>
</html>
