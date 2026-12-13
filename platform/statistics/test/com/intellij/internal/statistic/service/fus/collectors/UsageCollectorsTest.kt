// Copyright 2000-2026 JetBrains s.r.o. and contributors. Use of this source code is governed by the Apache 2.0 license.
package com.intellij.internal.statistic.service.fus.collectors

import com.intellij.openapi.extensions.DefaultPluginDescriptor
import com.intellij.openapi.extensions.ExtensionNotApplicableException
import com.intellij.testFramework.junit5.TestApplication
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertNull
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Assertions.assertTrue
import org.junit.jupiter.api.Test

@TestApplication
internal class UsageCollectorsTest {
  @Test
  fun `disabled extension points return no usage collectors`() {
    assertTrue(UsageCollectors.getApplicationCollectors(TestConsumer, allowedOnStartupOnly = true).isEmpty())
    assertTrue(UsageCollectors.getApplicationCollectors(TestConsumer, allowedOnStartupOnly = false).isEmpty())
    assertTrue(UsageCollectors.getProjectCollectors(TestConsumer).isEmpty())
  }

  @Test
  fun `neither accessor retries a collector that is not applicable`() {
    NotApplicableApplicationCollector.instantiations = 0
    val bean = UsageCollectorBean().apply {
      implementationClass = NotApplicableApplicationCollector::class.java.name
      setPluginDescriptor(DefaultPluginDescriptor("test"))
    }

    assertNull(bean.collectorIfApplicable)
    assertThrows(IllegalStateException::class.java) { bean.collector }
    assertNull(bean.collectorIfApplicable)
    assertEquals(1, NotApplicableApplicationCollector.instantiations)
  }
}

private object TestConsumer : UsagesCollectorConsumer

private class NotApplicableApplicationCollector : ApplicationUsagesCollector() {
  init {
    instantiations++
    throw ExtensionNotApplicableException.create()
  }

  @Suppress("OVERRIDE_DEPRECATION", "removal")
  override fun getGroupId(): String = "fustest.notapplicable.application"

  companion object {
    var instantiations = 0
  }
}
