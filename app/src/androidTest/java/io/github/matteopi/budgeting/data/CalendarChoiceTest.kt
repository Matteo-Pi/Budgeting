package io.github.matteopi.budgeting.data

import android.Manifest
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.rule.GrantPermissionRule
import io.github.matteopi.budgeting.data.settings.PlannerCalendarSettings
import io.github.matteopi.budgeting.domain.planner.CalendarState
import io.github.matteopi.budgeting.domain.planner.instances
import io.github.matteopi.budgeting.testing.DataTestSupport
import io.github.matteopi.budgeting.testing.TestCalendar
import io.github.matteopi.budgeting.ui.planner.settings.CalendarsViewModel
import java.time.LocalTime
import kotlin.test.assertEquals
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeout
import org.junit.After
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Choosing several calendars (docs/PLAN.md §13.7): ticks made one straight after another must all be kept. Each tick
 * used to read the saved choice and write it back separately, so a second tick before the first was saved replaced it
 * and only one calendar stayed linked.
 */
@RunWith(AndroidJUnit4::class)
class CalendarChoiceTest {
    @get:Rule
    val permissions: GrantPermissionRule = GrantPermissionRule.grant(Manifest.permission.READ_CALENDAR, Manifest.permission.WRITE_CALENDAR)

    private val container get() = DataTestSupport.container
    private lateinit var calendars: List<TestCalendar>

    @Before
    fun createCalendars() {
        calendars = listOf("Uni", "Personal", "Gym").map { TestCalendar.create(name = it) }
    }

    @After
    fun removeCalendars() {
        runBlocking { container.settingsStore.setPlannerCalendars(PlannerCalendarSettings()) }
        calendars.forEach { it.delete() }
    }

    private suspend fun savedIds(): Set<Long> = container.settingsStore.plannerCalendars.first().read.map { it.id }.toSet()

    private suspend fun waitFor(what: String, condition: suspend () -> Boolean) = withTimeout(20_000) {
        while (!condition()) delay(50)
    }

    @Test
    fun ticksMadeOneAfterAnotherAreAllKept() = runBlocking<Unit> {
        val viewModel = CalendarsViewModel(container.calendarAccess, container.settingsStore, container.plannerCalendar, container.plannerCalendarSync, container.appScope)
        val phone = container.calendarAccess.calendars().filter { info -> calendars.any { it.id == info.id } }
        assertEquals(3, phone.size)

        // Three ticks with no wait between them, as fast as a thumb can go.
        phone.forEach { viewModel.setShown(it, true) }
        waitFor("all three to be saved") { savedIds() == phone.map { it.id }.toSet() }

        // Unticking one, then another straight away, leaves just the third.
        viewModel.setShown(phone[0], false)
        viewModel.setShown(phone[1], false)
        waitFor("two to be unticked") { savedIds() == setOf(phone[2].id) }

        // And with all three ticked again, the Planner shows an event from each.
        phone.forEach { viewModel.setShown(it, true) }
        waitFor("all three again") { savedIds().size == 3 }
        val today = DataTestSupport.today()
        calendars.forEachIndexed { i, calendar ->
            calendar.addEvent("Event $i", today.atTime(LocalTime.of(9 + i, 0)), today.atTime(LocalTime.of(9 + i, 30)))
        }
        val zone = container.clock.zone()
        val from = today.atStartOfDay(zone).toInstant()
        val to = today.plusDays(1).atStartOfDay(zone).toInstant()
        val shown = withTimeout(20_000) {
            container.plannerCalendar.observe(from, to).first { it is CalendarState.Ready && it.instances.size >= 3 }
        }
        assertEquals(setOf("Event 0", "Event 1", "Event 2"), shown.instances.map { it.title }.toSet())

        // Opening the app asks for a sync: local calendars have nothing to sync, and nothing breaks.
        container.plannerCalendar.syncFromPhone()
        container.calendarAccess.requestSync()
    }
}
