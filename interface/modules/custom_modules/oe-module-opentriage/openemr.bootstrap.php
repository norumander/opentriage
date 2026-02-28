<?php

/**
 * Bootstrap for the OpenTriage module.
 *
 * Adds an "OpenTriage" tab to the patient demographics menu bar
 * that loads the clinical triage agent in an iframe.
 *
 * @package   OpenEMR
 * @link      https://www.open-emr.org
 * @author    OpenTriage Contributors
 * @copyright Copyright (c) 2026 OpenTriage Contributors
 * @license   https://github.com/openemr/openemr/blob/master/LICENSE GNU General Public License 3
 */

use OpenEMR\Core\OEGlobalsBag;
use OpenEMR\Menu\PatientMenuEvent;

/**
 * Append the OpenTriage tab to the patient menu.
 *
 * @param PatientMenuEvent $menuEvent
 */
function oe_module_opentriage_patient_menu(PatientMenuEvent $menuEvent)
{
    $menu = $menuEvent->getMenu();

    $triageItem = new \stdClass();
    $triageItem->label = 'OpenTriage';
    $triageItem->menu_id = 'opentriage';
    $triageItem->target = 'main';
    $triageItem->on_click = 'top.restoreSession()';
    // pid="true" causes PatientMenuRole to append $_SESSION['pid'] to the URL
    $triageItem->url = '/interface/modules/custom_modules/oe-module-opentriage/public/triage.php?pid=';
    $triageItem->pid = 'true';
    $triageItem->children = [];
    $triageItem->requirement = 0;

    $menu[] = $triageItem;
    $menuEvent->setMenu($menu);
}

$eventDispatcher = OEGlobalsBag::getInstance()->getKernel()->getEventDispatcher();
$eventDispatcher->addListener(PatientMenuEvent::MENU_UPDATE, 'oe_module_opentriage_patient_menu');
